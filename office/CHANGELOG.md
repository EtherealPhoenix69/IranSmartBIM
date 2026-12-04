# Project BIM Management System — Changelog

## Naming update (release candidate)

- Adopted the full descriptive name for the current application, package and Windows build.
- Preserved database compatibility, installer identity and archived migration fixtures.

- Legacy financial adoption without repricing; direct migration integration test from v0.9.4.
- Installer install/start/uninstall and user-data preservation gate.

# Office v0.9.9

- Validated restore with pre-restore safety snapshot, future-schema protection and safe spreadsheet/PDF exports.
- Packaged EXE smoke test and per-user Windows installer workflow.

# Office v0.9.8

- Frozen baseline budgets, planned value, actual expense ledger, earned value metrics and CSV dashboard.

# Office v0.9.7

- Audited DXF/PDF vector and optional IFC explicit-quantity preview/import.

# Office v0.9.6

- Project resource bank and unit-price recipes with explicit price application and immutable analysis snapshots.

# Office v0.9.5

- Contract-specific dated deduction rules, adjustment source, financial snapshots, approval audit and cumulative finance reports.
- Five-floor regression and legacy migration tests.

# Changelog

## 0.9.4 — Database safety and automated testing
- Consistent SQLite online backup and automatic pre-migration snapshot with integrity verification.
- Statement status and project-ID validation to avoid destructive regeneration or mis-scoped quantities.
- Dashboard earned value separated from cash payments.
- Explicit no-inline-edit takeoff table to prevent apparent edits that are never saved.
- Root-level GitHub Actions compatibility and regression tests.

# Changelog

## v0.9.3 — 2026-11-27

### Fixed
- برابرسازی موتور مالی برآورد و صورت‌وضعیت.
- جداسازی مقدار کل متره و مقدار اجرایی هر دوره.
- جلوگیری از اضافه‌برآورد مقدار تجمعی بیش از مقدار قرارداد/متره.
- تسهیم هزینه مستقیم ثابت در دوره‌های صورت‌وضعیت.
- حفظ ردیف‌های آرشیوی صورت‌وضعیت بعد از حذف متره با Snapshot و LEFT JOIN.
- جلوگیری از بازسازی صورت‌وضعیت قدیمی در حضور دوره‌های بعدی.
- مهاجرت ستون `pay_date` قدیمی به `payment_date` و حفظ سوابق پرداخت.
- بازیابی فیلدهای قرارداد و صفحه کنترل مالی از v0.9.1.
- اصلاح ذخیره پروژه برای update واقعی رکورد موجود.
- افزایش سقف نتایج جستجوی فهرست‌بها به 5000 و جلوگیری از افزودن ردیف بدون قیمت.
- صفحه‌بندی گزارش PDF و کشف فونت متناسب با Windows/Linux.
- اصلاح PyInstaller spec/launcher و جلوگیری از اعلام موفقیت Build ناموفق.

### Added
- دیالوگ ورود مقدار اجرای هر دوره در صورت‌وضعیت.
- آرشیو قابل انتخاب صورت‌وضعیت‌ها در UI.
- تست تطبیق سه صورت‌وضعیت 55/25/20 درصد با برآورد کامل.
- تست مهاجرت دیتابیس قدیمی و حفظ پرداخت‌ها و Snapshot صورت‌وضعیت.
