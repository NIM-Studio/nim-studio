"""Research metadata review workspace: no source writes, no signal/image processing."""
from pathlib import Path
import json
from collections import Counter
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,
    QPushButton,QComboBox,QTableWidget,QTableWidgetItem,QHeaderView,QInputDialog,
    QFileDialog,QMessageBox,QTabWidget,QCheckBox,QListWidget,QListWidgetItem,QAbstractItemView,QGridLayout)
from nim_studio.services.research_metadata import (FAMILIES, INTERVENTIONS, ASSESSMENTS,
    ASSAYS, PRIVATE, candidate_header, field_names, read_table, cohort_import, tsv, schema_catalog)

def item(value, editable=False):
    cell=QTableWidgetItem(str(value))
    if not editable: cell.setFlags(cell.flags() & ~Qt.ItemIsEditable)
    return cell

def show_value(value):
    return value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,default=str)

def parse_value(value):
    try: return json.loads(value)
    except (ValueError,TypeError): return value

class ResearchWorkspace(QWidget):
    """Lazy header review over the shared file inventory; manual entries are explicit."""
    def __init__(self, owner):
        super().__init__(owner)
        self.owner=owner; self.root=None; self.entries=[]; self.files_by_path={}
        self.scan_rows={}; self.records={}; self.headers={}; self.schema={}; self.schema_version=""
        self.current_id=None; self.cohort_values={}; self.cohort_defs={}; self.cohort_selected=set()
        self.cohort_ids=[]; self.variable=None; self._busy=False
        layout=QVBoxLayout(self)
        self.status=QLabel("Scan a dataset above, then review recordings or participant information below.")
        self.status.setWordWrap(True); self.status.setObjectName("HintLabel"); layout.addWidget(self.status)
        tabs=QTabWidget(); layout.addWidget(tabs)
        review=QWidget(); tabs.addTab(review,"Data types & recordings"); box=QVBoxLayout(review)
        controls=QHBoxLayout(); box.addLayout(controls)
        self.family=QComboBox(); self.family.addItem("All data families","")
        for key,(label,kind,_) in FAMILIES.items(): self.family.addItem(label+" · "+kind,key)
        self.family.currentIndexChanged.connect(self.filter_entries); controls.addWidget(self.family,2)
        self.search=QLineEdit(); self.search.setPlaceholderText("Filter paths / manual records"); self.search.textChanged.connect(self.filter_entries); controls.addWidget(self.search,2)
        self.scope=QComboBox(); self.scope.addItems(["All scopes","selected dataset","derivatives","sourcedata","code","stimuli","phenotype","manual"]); self.scope.currentIndexChanged.connect(self.filter_entries); controls.addWidget(self.scope)
        add=QPushButton("Add manual record"); add.clicked.connect(self.add_record); controls.addWidget(add)
        self.inventory=QTableWidget(0,5); self.inventory.setHorizontalHeaderLabels(["File / record","Data family","Scope","Evidence","Role"])
        self.inventory.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
        self.inventory.setSelectionBehavior(QAbstractItemView.SelectRows); self.inventory.setSelectionMode(QAbstractItemView.SingleSelection)
        self.inventory.setEditTriggers(QAbstractItemView.NoEditTriggers); self.inventory.itemSelectionChanged.connect(self.select_record); box.addWidget(self.inventory,2)
        advanced=QCheckBox("Show advanced recording details")
        box.addWidget(advanced)
        for column in (2,3,4): self.inventory.setColumnHidden(column,True)
        self.scope.hide()
        def toggle_recording_details(checked):
            for column in (2,3,4): self.inventory.setColumnHidden(column,not checked)
            self.scope.setVisible(checked)
            if not checked: self.scope.setCurrentIndex(0)
        advanced.toggled.connect(toggle_recording_details)
        self.filtered=QLabel(""); box.addWidget(self.filtered)
        paging=QHBoxLayout(); box.addLayout(paging); self.page=0
        for label,delta in [("Previous page",-1),("Next page",1)]:
            b=QPushButton(label); b.clicked.connect(lambda checked=False,d=delta:self.change_page(d)); paging.addWidget(b)
        paging.addStretch()
        editbar=QHBoxLayout(); box.addLayout(editbar)
        self.record_label=QLabel("Select a record"); self.record_label.setWordWrap(True); editbar.addWidget(self.record_label,1)
        self.family_edit=QComboBox()
        for key,(label,_,__) in FAMILIES.items(): self.family_edit.addItem(label,key)
        self.family_edit.currentIndexChanged.connect(self.change_family); editbar.addWidget(self.family_edit)
        self.header_button=QPushButton("Read available header"); self.header_button.clicked.connect(self.load_header); editbar.addWidget(self.header_button)
        self.schema_button=QPushButton("Load BIDS schema JSON"); self.schema_button.clicked.connect(self.load_schema); editbar.addWidget(self.schema_button)
        self.schema_button.hide(); advanced.toggled.connect(self.schema_button.setVisible)
        link_panel=QWidget(); link=QGridLayout(link_panel); box.addWidget(link_panel); link_panel.hide(); advanced.toggled.connect(link_panel.setVisible)
        self.link_fields={}
        for name,label in [("participant_id","Participant (coded)"),("session_id","Session / visit"),("linked_record","Linked recording / sample ID"),("custom_type","Custom type")]:
            w=QLineEdit(); w.setPlaceholderText(label); w.editingFinished.connect(self.save_links); self.link_fields[name]=w; index=len(self.link_fields)-1; link.addWidget(w,index//2,index%2)
        self.field_table=QTableWidget(0,4); self.field_table.setHorizontalHeaderLabels(["Field","Value (editable)","Source / state","Schema description / notes"])
        self.field_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch); self.field_table.horizontalHeader().setSectionResizeMode(3,QHeaderView.Stretch)
        self.field_table.itemChanged.connect(self.edit_value); box.addWidget(self.field_table,2)
        fieldbar=QHBoxLayout(); box.addLayout(fieldbar)
        field=QPushButton("Add custom field"); field.clicked.connect(self.add_field); fieldbar.addWidget(field)
        self.include=QCheckBox("Include this reviewed record in NIM export"); self.include.toggled.connect(self.include_record); fieldbar.addWidget(self.include)
        fieldbar.addStretch()
        note=QLabel("Values are candidates. Blank fields require manual entry or an approved source. No official validation is claimed. Only explicitly included records are exported; never enter direct identifiers.")
        note.setWordWrap(True); box.addWidget(note)
        cohort=QWidget(); tabs.addTab(cohort,"Cohort & participants"); cl=QVBoxLayout(cohort)
        self.cohort_mode=QComboBox(); self.cohort_mode.addItems(["Keep existing participant data", "Select existing variables", "Import / edit participant data"])
        self.cohort_mode.currentIndexChanged.connect(self.mode_changed); cl.addWidget(self.cohort_mode)
        self.cohort_note=QLabel("1. Choose a mode.  2. Import or select a variable.  3. Review its values and include it in the export. Source tables are never modified.")
        self.cohort_note.setWordWrap(True); cl.addWidget(self.cohort_note)
        cbar=QHBoxLayout(); cl.addLayout(cbar)
        self.variable_select=QComboBox(); self.variable_select.currentTextChanged.connect(self.show_variable); cbar.addWidget(self.variable_select,1)
        self.add_variable_button=QPushButton("Add variable"); self.add_variable_button.clicked.connect(self.add_variable); cbar.addWidget(self.add_variable_button)
        self.import_button=QPushButton("Import CSV / TSV / XLSX"); self.import_button.clicked.connect(self.import_cohort); cbar.addWidget(self.import_button)
        self.use_variable=QCheckBox("Include variable in participants export"); self.use_variable.toggled.connect(self.toggle_variable); cl.addWidget(self.use_variable)
        details_toggle=QPushButton("Advanced variable definition ▸")
        details_toggle.setCheckable(True); cl.addWidget(details_toggle)
        details=QWidget(); details_layout=QVBoxLayout(details); details_layout.setContentsMargins(0,0,0,0)
        details_toggle.toggled.connect(details.setVisible)
        details_toggle.toggled.connect(lambda checked: details_toggle.setText("Advanced variable definition ▾" if checked else "Advanced variable definition ▸"))
        cl.addWidget(details); details.hide()
        db=QGridLayout(); details_layout.addLayout(db)
        self.definition=QLineEdit(); self.definition.setPlaceholderText("Description"); self.definition.editingFinished.connect(self.save_definition); db.addWidget(QLabel("Description"),0,0); db.addWidget(self.definition,0,1)
        self.units=QLineEdit(); self.units.setPlaceholderText("Units (optional)"); self.units.editingFinished.connect(self.save_definition); db.addWidget(QLabel("Units"),1,0); db.addWidget(self.units,1,1)
        self.levels=QLineEdit(); self.levels.setPlaceholderText("Categories, e.g. HC=Healthy control, FTD=FTD"); self.levels.editingFinished.connect(self.save_definition); db.addWidget(QLabel("Categories"),2,0); db.addWidget(self.levels,2,1)
        db2=QHBoxLayout(); details_layout.addLayout(db2)
        self.value_type=QComboBox(); self.value_type.addItems(["unspecified","string","integer","number","categorical","ordinal"]); self.value_type.currentIndexChanged.connect(self.save_definition); db2.addWidget(QLabel("Value type")); db2.addWidget(self.value_type)
        self.term_url=QLineEdit(); self.term_url.setPlaceholderText("Controlled vocabulary URI (optional)"); self.term_url.editingFinished.connect(self.save_definition); db2.addWidget(self.term_url)
        self.cohort_overview=QLabel("No variables yet. Scan or import a participant table."); self.cohort_overview.setWordWrap(True); cl.addWidget(self.cohort_overview)
        self.cohort_table=QTableWidget(0,2); self.cohort_table.setHorizontalHeaderLabels(["Participant ID","Value / category"]); self.cohort_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch); self.cohort_table.itemChanged.connect(self.cohort_edit); cl.addWidget(self.cohort_table)
        self.mode_changed()

    def changed(self):
        if hasattr(self.owner,"metadata_preview_text"): self.owner.refresh_metadata_preview()

    def reset(self):
        self.root=None; self.entries=[]; self.files_by_path={}; self.scan_rows={}; self.records={}; self.headers={}
        self.cohort_values={}; self.cohort_defs={}; self.cohort_ids=[]; self.cohort_selected=set()
        self.current_id=None; self.variable=None; self.refresh_variables(); self.filter_entries()
        self.status.setText("Dataset changed. Scan the selected path to refresh the inventory.")

    def accept_inventory(self, root, entries, summary, errors, headers=None):
        root=Path(root).resolve()
        if self.root!=root: self.reset()
        self.root=root; self.headers=dict(headers or {}); self.entries=entries; self.files_by_path={e.path:e for e in entries}
        self.scan_rows={r["relative_path"]:r for r in summary["scans"]}
        self.cohort_ids=sorted(set(summary["subjects"])|set(summary.get("existing_participants",{})))
        existing=summary.get("existing_participants",{})
        for identifier, values in existing.items():
            for col,value in values.items():
                if col!="participant_id": self.cohort_values.setdefault(col,{}).setdefault(identifier,value or "")
        for col,d in summary.get("existing_participants_json",{}).items():
            if col!="participant_id" and isinstance(d,dict): self.cohort_defs.setdefault(col,dict(d))
        self.cohort_selected.update(col for col in summary.get("existing_participant_columns",[]) if col!="participant_id")
        counts=Counter(e.family for e in entries)
        self.status.setText(f"{len(entries):,} accessible files · {len(counts)} suggested data families · {len(errors)} scan errors. Classification is a proposal; supported lightweight headers prefilled; additional reads available on demand.")
        self.refresh_variables(); self.filter_entries()

    def change_page(self, delta):
        self.page=max(0,self.page+delta); self.filter_entries(False)

    def filter_entries(self, reset=True):
        if reset is not False: self.page=0
        if not hasattr(self,"inventory"): return
        family=self.family.currentData(); search=self.search.text().lower(); scope=self.scope.currentText()
        records=[]
        for e in self.entries:
            f=self.records.get(e.path,{}).get("family",e.family)
            if (not family or f==family) and search in e.path.lower() and (scope=="All scopes" or scope==e.scope):
                records.append((e.path,f,e.scope,e.evidence,e.role))
        for key,r in self.records.items():
            if r.get("manual") and (not family or r["family"]==family) and search in key.lower() and scope in ("All scopes","manual"):
                records.append((key,r["family"],"manual","user entry","manual record"))
        if self.page*500>=len(records): self.page=max(0,(len(records)-1)//500)
        rows=records[self.page*500:(self.page+1)*500]
        self.inventory.blockSignals(True); self.inventory.setRowCount(len(rows))
        for i,row in enumerate(rows):
            path,f,*rest=row
            for j,text in enumerate((path,FAMILIES[f][0],*rest)): self.inventory.setItem(i,j,item(text))
        self.inventory.clearSelection(); self.inventory.blockSignals(False)
        self.filtered.setText(f"{len(records):,} matching records · page {self.page+1} · up to 500 displayed")
        if rows and self.current_id in [r[0] for r in rows]:
            self.inventory.selectRow([r[0] for r in rows].index(self.current_id))
        else:
            self.current_id=None; self.populate()

    def ensure_record(self,key):
        if key not in self.records:
            e=self.files_by_path[key]; scan=self.scan_rows.get(key,{})
            self.records[key]={"family":e.family,"manual":False,"include":False,"participant_id":scan.get("participant_id",""),"session_id":scan.get("session_id",""),"linked_record":"","custom_type":"","values":{},"sources":{}}
        return self.records[key]

    def select_record(self):
        selected=self.inventory.selectedItems()
        if not selected: return
        self.current_id=self.inventory.item(selected[0].row(),0).text(); self.ensure_record(self.current_id); self.populate()

    def add_record(self):
        name,ok=QInputDialog.getText(self,"Manual record","Unique coded record ID (e.g. stimulation-001)")
        if not ok or not name.strip(): return
        key="manual:"+name.strip()
        if key in self.records: QMessageBox.warning(self,"Existing record","Choose a unique ID."); return
        self.records[key]={"family":self.family.currentData() or "custom","manual":True,"include":False,"participant_id":"","session_id":"","linked_record":"","custom_type":"","values":{},"sources":{}}
        self.current_id=key; self.search.clear(); self.scope.setCurrentText("All scopes"); self.family.setCurrentIndex(0); self.filter_entries(); self.current_id=key; self.populate()

    def candidate_values(self,key,r):
        values={}; sources={}
        # Only selected catalogue fields from inherited or existing sidecar metadata.
        scan=self.scan_rows.get(key,{})
        allowed=set(field_names(r["family"])) | {"ImageShape","VoxelSize","SpatialUnits","ChannelCount","ChannelSamplingFrequencies","RecordingDuration","ContainerFormat","TopLevelGroupCount","ImageAxes","DataType","Columns","Modality"}
        for k,v in scan.get("bids_metadata",{}).items():
            if k in allowed: values[k]=v; sources[k]=scan.get("metadata_sources",{}).get(k,"scan")
        for k,v in self.headers.get(key,({}, ""))[0].items():
            if k in values and values[k]!=v:
                sources[k]+=" / conflicting header candidate: "+show_value(v)
            elif k not in values: values[k]=v; sources[k]=self.headers[key][1]
        # For support/other scopes, a local matching JSON can be read on demand.
        # Avoid scanning unrelated tabular data or copying arbitrary identifiers.
        if self.root and key in self.files_by_path and key not in self.scan_rows:
            from nim_studio.services.metadata_sources import inherited_metadata
            try:
                for k,v in inherited_metadata(self.root,self.root/key).items():
                    if k in allowed and k not in values: values[k]=v; sources[k]="associated JSON"
            except (OSError,ValueError): pass
        values.update(r["values"]); sources.update(r["sources"])
        return values,sources

    def populate(self):
        self._busy=True
        try:
            r=self.records.get(self.current_id)
            self.field_table.setRowCount(0); self.record_label.setText(self.current_id or "Select a record")
            for w in self.link_fields.values(): w.setEnabled(bool(r))
            self.include.setEnabled(bool(r)); self.family_edit.setEnabled(bool(r)); self.header_button.setEnabled(bool(r and not r["manual"]))
            if not r:
                self.include.setChecked(False)
                for w in self.link_fields.values(): w.clear()
                return
            self.family_edit.setCurrentIndex(self.family_edit.findData(r["family"])); self.include.setChecked(r["include"])
            for name,w in self.link_fields.items(): w.setText(r.get(name,""))
            values,sources=self.candidate_values(self.current_id,r)
            fields=list(dict.fromkeys(field_names(r["family"])+list(values)))
            self.field_table.setRowCount(len(fields))
            for i,k in enumerate(fields):
                definition=self.schema.get(k,{})
                desc=definition.get("description","") if isinstance(definition,dict) else ""
                self.field_table.setItem(i,0,item(k)); self.field_table.setItem(i,1,item(show_value(values[k]) if k in values else "",True)); self.field_table.setItem(i,2,item(sources.get(k,"Missing / manual entry"))); self.field_table.setItem(i,3,item(desc))
        finally: self._busy=False

    def change_family(self):
        if self._busy or not self.current_id: return
        self.records[self.current_id]["family"]=self.family_edit.currentData();
        self.family.setCurrentIndex(0); self.filter_entries(); self.populate(); self.changed()

    def save_links(self):
        if self._busy or not self.current_id: return
        for key,w in self.link_fields.items(): self.records[self.current_id][key]=w.text().strip()
        self.changed()

    def edit_value(self,cell):
        if self._busy or not self.current_id or cell.column()!=1: return
        k=self.field_table.item(cell.row(),0).text(); r=self.records[self.current_id]
        r["values"][k]=parse_value(cell.text()) if cell.text().strip() else "n/a"; r["sources"][k]="manual edit"
        self._busy=True; self.field_table.setItem(cell.row(),2,item("manual edit")); self._busy=False; self.changed()

    def include_record(self,value):
        if self._busy or not self.current_id: return
        self.records[self.current_id]["include"]=value; self.changed()

    def add_field(self):
        if not self.current_id: return
        if self.schema:
            name,ok=QInputDialog.getItem(self,"Add field","Select schema field or type a custom name",sorted(self.schema),0,True)
        else:
            name,ok=QInputDialog.getText(self,"Custom field","Field name")
        if ok and name.strip():
            r=self.records[self.current_id]; r["values"].setdefault(name.strip(),""); r["sources"].setdefault(name.strip(),"manual"); self.populate()

    def load_header(self):
        if not self.current_id or not self.root or self.current_id not in self.files_by_path: return
        path=(self.root/self.current_id).resolve()
        if self.root not in path.parents: return
        self.headers[self.current_id]=candidate_header(path)
        fields,status=self.headers[self.current_id]
        self.populate(); self.record_label.setText(self.current_id+" · "+status); self.changed()

    def load_schema(self):
        filename,_=QFileDialog.getOpenFileName(self,"Select exported BIDS schema JSON","","JSON (*.json)")
        if not filename: return
        try:
            version,defs=schema_catalog(filename)
            self.schema={v.get("name",k):v for k,v in defs.items()}; self.schema_version=version
            self.populate(); QMessageBox.information(self,"Schema reference loaded",f"{len(self.schema)} field definitions · {version}. Conditional rules are not evaluated by this reference viewer; use the official validator.")
        except Exception as exc: QMessageBox.warning(self,"Schema import failed",str(exc))

    def mode_changed(self):
        mode=self.cohort_mode.currentIndex()
        self.variable_select.setEnabled(True); self.use_variable.setEnabled(mode>0)
        self.add_variable_button.setEnabled(mode==2); self.import_button.setEnabled(mode==2)
        for w in (self.definition,self.units,self.levels,self.value_type,self.term_url): w.setEnabled(mode==2)
        self.cohort_table.setEnabled(True)
        self.cohort_table.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed if mode==2 else QAbstractItemView.NoEditTriggers)
        for i in range(self.cohort_table.rowCount()):
            widget=self.cohort_table.cellWidget(i,1)
            if widget is not None: widget.setEnabled(mode==2)
        self.cohort_overview.setText(f"{len(self.cohort_ids)} participants · {len(set(self.cohort_values) | set(self.cohort_defs))} variables · {len(self.cohort_selected)} selected for review")
        self.changed()

    def refresh_variables(self):
        selected=self.variable_select.currentText(); self.variable_select.blockSignals(True); self.variable_select.clear()
        self.variable_select.addItems(sorted(set(self.cohort_values)|set(self.cohort_defs)))
        if selected: self.variable_select.setCurrentText(selected)
        self.variable_select.blockSignals(False); self.show_variable(self.variable_select.currentText())
        self.mode_changed()

    def show_variable(self,key):
        self._busy=True
        try:
            self.variable=key or None; self.use_variable.setChecked(key in self.cohort_selected)
            d=self.cohort_defs.get(key,{})
            self.definition.setText(str(d.get("Description",""))); self.units.setText(str(d.get("Units","")))
            self.value_type.setCurrentText(str(d.get("NIMValueType","unspecified"))); self.term_url.setText(str(d.get("TermURL","")))
            levels=d.get("Levels",{}); self.levels.setText(", ".join(f"{k}={v}" for k,v in levels.items()) if isinstance(levels,dict) else "")
            self.cohort_table.setRowCount(len(self.cohort_ids) if key else 0)
            for i,identifier in enumerate(self.cohort_ids if key else []):
                self.cohort_table.setItem(i,0,item(identifier))
                val=self.cohort_values.get(key,{}).get(identifier,"")
                if isinstance(levels,dict) and levels:
                    combo=QComboBox(); combo.addItems(list(dict.fromkeys(["","n/a",*levels.keys(),str(val)]))); combo.setCurrentText(str(val))
                    combo.currentTextChanged.connect(lambda value,p=identifier,k=key:self.set_cohort(p,k,value)); self.cohort_table.setCellWidget(i,1,combo)
                else:
                    self.cohort_table.removeCellWidget(i,1); self.cohort_table.setItem(i,1,item(val,True))
                cell_widget=self.cohort_table.cellWidget(i,1)
                if cell_widget is not None: cell_widget.setEnabled(self.cohort_mode.currentIndex()==2)
        finally: self._busy=False

    def set_cohort(self,identifier,key,value):
        if not self._busy and self.cohort_mode.currentIndex()==2:
            typ=self.cohort_defs.get(key,{}).get("NIMValueType")
            if value not in ("","n/a") and typ in ("integer","number"):
                try: int(value) if typ=="integer" else float(value)
                except (ValueError,TypeError):
                    QMessageBox.warning(self,"Check value","Enter a "+typ+" or n/a.")
                    self.show_variable(key)
                    return
            self.cohort_values.setdefault(key,{})[identifier]=value; self.changed()

    def cohort_edit(self,cell):
        if not self._busy and self.variable and cell.column()==1: self.set_cohort(self.cohort_table.item(cell.row(),0).text(),self.variable,cell.text())

    def toggle_variable(self,checked):
        if self._busy or not self.variable: return
        if checked: self.cohort_selected.add(self.variable)
        else: self.cohort_selected.discard(self.variable)
        self.mode_changed()

    def save_definition(self):
        if self._busy or not self.variable: return
        d=self.cohort_defs.setdefault(self.variable,{})
        d["Description"]=self.definition.text().strip() or "Researcher-defined variable: "+self.variable
        if self.value_type.currentText()!="unspecified": d["NIMValueType"]=self.value_type.currentText()
        else: d.pop("NIMValueType",None)
        if self.term_url.text().strip(): d["TermURL"]=self.term_url.text().strip()
        else: d.pop("TermURL",None)
        if self.units.text().strip(): d["Units"]=self.units.text().strip()
        else: d.pop("Units",None)
        levels={}
        for value in self.levels.text().split(","):
            key,sep,description=value.strip().partition("=")
            if key: levels[key.strip()]=description.strip() if sep else key.strip()
        if levels: d["Levels"]=levels
        else: d.pop("Levels",None)
        self.show_variable(self.variable); self.changed()

    def add_variable(self):
        name,ok=QInputDialog.getText(self,"Add cohort variable","Variable name (e.g. group, site, diagnosis)")
        if not ok or not name.strip() or name.strip()=="participant_id": return
        name=name.strip(); self.cohort_values.setdefault(name,{}); self.cohort_defs.setdefault(name,{"Description":"Researcher-defined variable: "+name}); self.refresh_variables(); self.variable_select.setCurrentText(name)

    def import_cohort(self):
        filename,_=QFileDialog.getOpenFileName(self,"Import authorized participant information","","Tables (*.tsv *.csv *.xlsx)")
        if not filename: return
        try:
            cols,rows=read_table(filename); idcol,ok=QInputDialog.getItem(self,"Participant mapping","Identifier column (text IDs preserve leading zeros)",cols,cols.index("participant_id") if "participant_id" in cols else 0,False)
            if not ok: return
            mapped=cohort_import(rows,idcol,self.cohort_ids)
            if QMessageBox.question(self,"Review import",f"Matched {len(mapped)} participants. Columns: {', '.join(c for c in cols if c!=idcol)}. Import values for review? New columns are not automatically included.")!=QMessageBox.Yes: return
            for identifier,values in mapped.items():
                for col,value in values.items(): self.cohort_values.setdefault(col,{})[identifier]=value
            self.refresh_variables(); self.changed()
        except Exception as exc: QMessageBox.warning(self,"Import not applied",str(exc))

    def active_cohort_columns(self,existing):
        if self.cohort_mode.currentIndex()==0: return list(existing)
        if self.cohort_mode.currentIndex()==1: return [k for k in existing if k in self.cohort_selected]
        return sorted(self.cohort_selected)

    def participant_value(self,identifier,col,default):
        if self.cohort_mode.currentIndex()==2 and col in self.cohort_selected:
            return self.cohort_values.get(col,{}).get(identifier,default) or "n/a"
        return default

    def participant_dictionary(self,col,default):
        return self.cohort_defs.get(col,default) if self.cohort_mode.currentIndex()==2 and col in self.cohort_selected else default

    def output_names(self):
        groups={self.output_group(r["family"]) for r in self.records.values() if r["include"]}
        names=[f"nim_{g}.{ext}" for g in sorted(groups) for ext in ("tsv","json")]
        if self.entries: names.append("nim_file_inventory.tsv")
        return names

    @staticmethod
    def output_group(family):
        return "interventions" if family in INTERVENTIONS else "assessments" if family in ASSESSMENTS else "specimens" if family=="specimen" else "assays" if family in ASSAYS else "recordings"

    def outputs(self, requested=None):
        """One selected record per row, field-level provenance in JSON columns."""
        grouped={}
        columns=["record_id","family","standard_status","participant_id","session_id","linked_record","custom_type","source_path","metadata_json","provenance_json"]
        for key,r in self.records.items():
            if not r["include"]: continue
            group=self.output_group(r["family"])
            if requested is not None and not ({f"nim_{group}.tsv",f"nim_{group}.json"} & requested): continue
            values,sources=self.candidate_values(key,r)
            grouped.setdefault(group,[]).append(dict(record_id=key,family=r["family"],standard_status=FAMILIES[r["family"]][1],participant_id=r["participant_id"],session_id=r["session_id"],linked_record=r["linked_record"],custom_type=r["custom_type"],source_path="" if r["manual"] else key,metadata_json=json.dumps(values,ensure_ascii=False,default=str),provenance_json=json.dumps(sources,ensure_ascii=False,default=str)))
        result={}
        for group,rows in grouped.items():
            result["nim_"+group+".tsv"]=tsv(rows,columns)
            result["nim_"+group+".json"]=json.dumps({c:{"Description":c.replace("_"," ")} for c in columns},indent=2)
        if self.entries and (requested is None or "nim_file_inventory.tsv" in requested):
            rows=[dict(path=e.path,size_bytes=e.size,family=self.records.get(e.path,{}).get("family",e.family),scope=e.scope,evidence=e.evidence,role=e.role) for e in self.entries]
            result["nim_file_inventory.tsv"]=tsv(rows,["path","size_bytes","family","scope","evidence","role"])
        return result
