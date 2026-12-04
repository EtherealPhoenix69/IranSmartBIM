"""A project-scoped resource and recipe editor."""
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QLineEdit,QComboBox,
    QDoubleSpinBox,QPushButton,QLabel,QPlainTextEdit,QMessageBox)
from ..services.resources import CATEGORIES,save_resource,set_recipe_line,calculate_recipe,apply_recipe

class ResourceDialog(QDialog):
    def __init__(self,parent,con,pid):
        super().__init__(parent); self.con=con; self.pid=pid
        self.setWindowTitle('بانک منابع و آنالیز قیمت واحد'); self.resize(820,680)
        layout=QVBoxLayout(self); form=QFormLayout(); layout.addLayout(form)
        self.code=QLineEdit(); self.name=QLineEdit(); self.category=QComboBox(); self.category.addItems(CATEGORIES)
        self.unit=QLineEdit(); self.price=QDoubleSpinBox(); self.price.setRange(0,1e15); self.price.setDecimals(2); self.source=QLineEdit()
        for label,widget in [('کد منبع',self.code),('نام',self.name),('نوع',self.category),('واحد',self.unit),('قیمت واحد ریال',self.price),('منبع قیمت',self.source)]: form.addRow(label,widget)
        save=QPushButton('ثبت / به‌روزرسانی منبع'); save.clicked.connect(self.save); form.addRow(save)
        self.takeoff=QComboBox(); self.resource=QComboBox()
        self.qty=QDoubleSpinBox(); self.qty.setDecimals(6); self.qty.setRange(0,1e9)
        self.waste=QDoubleSpinBox(); self.waste.setRange(0,100); self.waste.setDecimals(3)
        form.addRow('ردیف متره',self.takeoff); form.addRow('منبع',self.resource)
        form.addRow('مقدار منبع برای یک واحد خروجی (صفر = حذف)',self.qty); form.addRow('پرت منبع درصد',self.waste)
        setline=QPushButton('ثبت مقدار منبع در آنالیز'); setline.clicked.connect(self.set_line); form.addRow(setline)
        self.preview=QPlainTextEdit(); self.preview.setReadOnly(True); layout.addWidget(self.preview)
        apply=QPushButton('اعمال قیمت واحد محاسبه‌شده به متره'); apply.clicked.connect(self.apply); layout.addWidget(apply)
        self.takeoff.currentIndexChanged.connect(self.refresh); self.load()
    def load(self):
        old=self.takeoff.currentData(); self.takeoff.blockSignals(True); self.takeoff.clear()
        for row in self.con.execute('SELECT id,item_code,description,unit FROM takeoff_lines WHERE project_id=? ORDER BY id',(self.pid,)):
            self.takeoff.addItem(f"{row['item_code']} | {row['description'][:45]} | {row['unit']}",row['id'])
        if old is not None: self.takeoff.setCurrentIndex(max(0,self.takeoff.findData(old)))
        self.takeoff.blockSignals(False); self.resource.clear()
        for row in self.con.execute('SELECT * FROM resources WHERE project_id=? ORDER BY code',(self.pid,)):
            self.resource.addItem(f"{row['code']} | {row['name']} | {row['unit']} | {row['unit_price']}",row['id'])
        self.refresh()
    def save(self):
        try: save_resource(self.con,self.pid,self.code.text(),self.name.text(),self.category.currentText(),self.unit.text(),self.price.value(),self.source.text()); self.load()
        except Exception as exc: QMessageBox.warning(self,'خطا',str(exc))
    def set_line(self):
        try:
            if self.takeoff.currentData() is None or self.resource.currentData() is None: raise ValueError('ردیف متره و منبع را انتخاب کنید')
            set_recipe_line(self.con,self.pid,self.takeoff.currentData(),self.resource.currentData(),self.qty.value(),self.waste.value()); self.refresh()
        except Exception as exc: QMessageBox.warning(self,'خطا',str(exc))
    def refresh(self,*args):
        tid=self.takeoff.currentData()
        if tid is None: self.preview.clear(); return
        try:
            r=calculate_recipe(self.con,self.pid,tid)
            lines=[f"{x['code']} | {x['name']} | {x['quantity']} {x['unit']} | {x['waste_percent']}% | {x['cost']} ریال" for x in r['components']]
            lines += [f"{k}: {v:,.2f}" for k,v in r['breakdown'].items()]
            self.preview.setPlainText('\n'.join(lines+[f"قیمت واحد: {r['unit_price']:,} ریال"]))
        except Exception as exc: self.preview.setPlainText(str(exc))
    def apply(self):
        if self.takeoff.currentData() is None: return
        if QMessageBox.question(self,'اعمال','قیمت واحد فعلی متره جایگزین شود؟ سوابق صورت‌وضعیت تغییر نمی‌کند.')!=QMessageBox.Yes: return
        try: apply_recipe(self.con,self.pid,self.takeoff.currentData()); QMessageBox.information(self,'آنالیز','قیمت جدید ثبت شد')
        except Exception as exc: QMessageBox.warning(self,'خطا',str(exc))
