"""Explicit baseline, planned value and actual cost entry."""
from datetime import date
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QLineEdit,QComboBox,
    QPushButton,QLabel,QPlainTextEdit,QMessageBox,QDoubleSpinBox,QFileDialog)
from ..services.cost_control import capture_baseline,add_plan,add_cost,metrics
import csv

class CostControlDialog(QDialog):
    def __init__(self,parent,con,pid,coefficients):
        super().__init__(parent); self.con=con;self.pid=pid;self.coefficients=coefficients
        self.setWindowTitle('کنترل هزینه پروژه و ارزش کسب‌شده'); self.resize(820,680)
        layout=QVBoxLayout(self); hint=QLabel('برنامه تجمعی و هزینه واقعی باید مستند و کامل باشند. پرداخت‌های نقدی هزینه واقعی نیستند. EV بر اساس بودجه مبنا و مقادیر تأییدشده محاسبه می‌شود.');hint.setWordWrap(True);layout.addWidget(hint)
        form=QFormLayout();layout.addLayout(form)
        self.day=QLineEdit(date.today().isoformat());self.label=QLineEdit();self.baseline=QComboBox()
        form.addRow('تاریخ میلادی ISO (ثبت و گزارش)',self.day);form.addRow('عنوان مبنا',self.label)
        b=QPushButton('ثبت نسخه جدید بودجه مبنا');b.clicked.connect(self.capture);form.addRow(b);form.addRow('نسخه مبنا',self.baseline)
        self.pct=QDoubleSpinBox();self.pct.setRange(0,100);self.pct.setDecimals(3);form.addRow('درصد برنامه تجمعی تا تاریخ',self.pct)
        b=QPushButton('ثبت برنامه تجمعی');b.clicked.connect(self.plan);form.addRow(b)
        self.category=QComboBox();self.category.addItems(['material','labor','equipment','other'])
        self.amount=QDoubleSpinBox();self.amount.setRange(0,1e15);self.amount.setDecimals(0)
        self.reference=QLineEdit();self.desc=QLineEdit()
        for label,widget in [('نوع هزینه',self.category),('هزینه واقعی ریال',self.amount),('شماره مرجع یکتا',self.reference),('شرح هزینه',self.desc)]:form.addRow(label,widget)
        b=QPushButton('ثبت هزینه واقعی');b.clicked.connect(self.cost);form.addRow(b)
        self.output=QPlainTextEdit();self.output.setReadOnly(True);layout.addWidget(self.output)
        b=QPushButton('به‌روزرسانی شاخص‌ها');b.clicked.connect(self.refresh);layout.addWidget(b)
        b=QPushButton('خروجی CSV کنترل هزینه');b.clicked.connect(self.export);layout.addWidget(b)
        self.baseline.currentIndexChanged.connect(self.refresh);self.load()
    def load(self):
        old=self.baseline.currentData();self.baseline.blockSignals(True);self.baseline.clear()
        for r in self.con.execute('SELECT * FROM cost_baselines WHERE project_id=? ORDER BY id DESC',(self.pid,)):
            self.baseline.addItem(f"{r['label']} | {r['baseline_date']} | {r['budget']} ریال",r['id'])
        if old is not None:self.baseline.setCurrentIndex(max(0,self.baseline.findData(old)))
        self.baseline.blockSignals(False);self.refresh()
    def capture(self):
        if QMessageBox.question(self,'بودجه مبنا','نسخه مستقل بودجه از متره فعلی ایجاد شود؟ تاریخ و محدوده را بررسی کنید.')!=QMessageBox.Yes:return
        try:capture_baseline(self.con,self.pid,self.label.text(),self.day.text(),self.coefficients);self.load()
        except Exception as exc:QMessageBox.warning(self,'خطا',str(exc))
    def plan(self):
        try:add_plan(self.con,self.pid,self.baseline.currentData(),self.day.text(),self.pct.value());self.refresh()
        except Exception as exc:QMessageBox.warning(self,'خطا',str(exc))
    def cost(self):
        try:add_cost(self.con,self.pid,self.day.text(),self.category.currentText(),self.amount.value(),self.reference.text(),self.desc.text());self.refresh()
        except Exception as exc:QMessageBox.warning(self,'خطا',str(exc))
    def refresh(self,*args):
        self.result=None
        if self.baseline.currentData() is None:self.output.setPlainText('ابتدا مبنا ایجاد کنید');return
        try:
            self.result=metrics(self.con,self.pid,self.baseline.currentData(),self.day.text())
            self.output.setPlainText('\n'.join(f"{key}: {value if value is not None else 'تعریف نشده'}" for key,value in self.result.items()))
        except Exception as exc:self.output.setPlainText(str(exc))
    def export(self):
        self.refresh()
        if self.result is None:return
        path,_=QFileDialog.getSaveFileName(self,'خروجی شاخص‌ها','','CSV (*.csv)')
        if not path:return
        try:
            with open(path,'w',encoding='utf-8-sig',newline='') as stream:
                writer=csv.writer(stream);writer.writerow(['baseline_id',self.baseline.currentData()]);writer.writerow(['as_of',self.day.text()]);writer.writerow(['metric','value'])
                for key,value in self.result.items():
                    if isinstance(value,dict):
                        writer.writerows((f'{key}.{k}',v) for k,v in value.items())
                    else:writer.writerow([key,value if value is not None else ''])
        except Exception as exc:QMessageBox.warning(self,'خطا',str(exc))
