"""Human-reviewed measurement import into an existing takeoff row."""
from pathlib import Path
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QComboBox,QLineEdit,QLabel,
    QPushButton,QFileDialog,QMessageBox)
from ..services.drawing_takeoff import preview,apply_measurement,file_hash

class DrawingDialog(QDialog):
    def __init__(self,parent,con,pid):
        super().__init__(parent); self.con=con; self.pid=pid; self.path=None; self.digest=None; self.rows=[]
        self.setWindowTitle('پیش‌نمایش متره نقشه'); self.resize(880,420)
        root=QVBoxLayout(self)
        hint=QLabel('فقط اندازه‌های هندسی پشتیبانی‌شده یا مقادیر صریح IFC. هیچ مقیاس یا تطبیق ردیف خودکار نیست. PDF اسکن‌شده، منحنی و اجزای تو در تو ممکن است خوانده نشوند. ضریب تبدیل باید برای نوع مقدار (طول، مساحت، حجم) صحیح باشد.'); hint.setWordWrap(True); root.addWidget(hint)
        open_button=QPushButton('انتخاب فایل'); open_button.clicked.connect(self.choose); root.addWidget(open_button)
        self.file_label=QLabel('فایلی انتخاب نشده'); root.addWidget(self.file_label)
        form=QFormLayout(); root.addLayout(form)
        self.measurement=QComboBox(); self.takeoff=QComboBox(); self.factor=QLineEdit(); self.factor.setPlaceholderText('مثال: 0.001 برای mm به m؛ 0.000001 برای mm² به m²')
        self.unit=QLineEdit(); self.unit.setPlaceholderText('واحد ردیف مقصد را عیناً وارد کنید')
        for row in con.execute('SELECT id,item_code,unit,description FROM takeoff_lines WHERE project_id=? ORDER BY id',(pid,)):
            self.takeoff.addItem(f"{row['item_code']} | {row['description'][:45]} | {row['unit']}",row['id'])
        form.addRow('مقدار استخراج‌شده',self.measurement); form.addRow('ردیف مقصد',self.takeoff); form.addRow('ضریب تبدیل',self.factor); form.addRow('تأیید واحد مقصد',self.unit)
        apply=QPushButton('افزودن مقدار به متره'); apply.clicked.connect(self.apply); root.addWidget(apply)
    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,'انتخاب نقشه','','Drawings (*.dxf *.pdf *.ifc)')
        if not path: return
        self.path=None; self.digest=None; self.rows=[]; self.measurement.clear()
        try:
            self.digest,self.rows=preview(path); self.path=path
            for i,row in enumerate(self.rows):
                self.measurement.addItem(f"{row.locator} | {row.metric} | {row.value:.6g} {row.unit}",i)
            self.file_label.setText(f'{Path(path).name} | {len(self.rows)} مقدار پیشنهادی')
        except Exception as exc: QMessageBox.warning(self,'خطای خواندن',str(exc))
    def apply(self):
        i=self.measurement.currentData(); tid=self.takeoff.currentData()
        if self.path is None or i is None or tid is None: return
        if QMessageBox.question(self,'تأیید مهندسی','مقیاس، واحد و تطبیق ردیف بررسی شده‌اند؟ مقدار به متره موجود اضافه می‌شود.')!=QMessageBox.Yes: return
        try:
            if file_hash(self.path)!=self.digest: raise ValueError('فایل تغییر کرده است؛ پیش‌نمایش جدید لازم است.')
            qty=apply_measurement(self.con,self.pid,tid,self.path,self.digest,self.rows[i],self.factor.text(),self.unit.text())
            QMessageBox.information(self,'ثبت',f'{qty} به مقدار متره افزوده شد')
        except Exception as exc: QMessageBox.warning(self,'خطا',str(exc))
