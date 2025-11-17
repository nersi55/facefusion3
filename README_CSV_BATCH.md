# FaceFusion3 - CSV Batch Processing

این نسخه از FaceFusion شامل قابلیت پردازش دسته‌ای با فایل CSV است.

## ✨ ویژگی‌های جدید

- ✅ **پردازش دسته‌ای فایل‌ها از طریق CSV** - پردازش چندین فایل به صورت خودکار
- ✅ **پشتیبانی از مسیرهای مطلق در CSV** - استفاده از مسیرهای کامل فایل‌ها
- ✅ **نمایش تنظیمات فعلی** - مشاهده تنظیمات اعمال شده هنگام آپلود CSV
- ✅ **رفع مشکل trim_frame** - پردازش کامل همه ویدیوها بدون کوتاه شدن
- ✅ **نام منحصر به فرد برای خروجی** - هر فایل با نام منحصر به فرد ذخیره می‌شود
- ✅ **نمایش لیست فایل‌های خروجی** - مشاهده همه فایل‌های پردازش شده

## 📋 نحوه استفاده

### 1. تنظیمات را انجام دهید
- Processors (face_swapper، face_enhancer، ...)
- Face Detector (model، size، score)
- Face Selector (mode، order، gender، age)
- Output Options (quality، encoder)
- سایر تنظیمات مورد نیاز

### 2. Source file را انتخاب کنید
- تصویر یا ویدیو source را انتخاب کنید

### 3. Output directory را مشخص کنید
- مسیر دایرکتوری خروجی را وارد کنید

### 4. CSV را آپلود کنید
- در بخش **"CSV Batch"** فایل CSV را آپلود کنید
- تنظیمات فعلی نمایش داده می‌شود

### 5. پردازش را شروع کنید
- روی **"Process CSV Batch"** کلیک کنید
- همه فایل‌ها به صورت خودکار پردازش می‌شوند

## 📄 فرمت فایل CSV

فایل CSV باید شامل مسیر فایل‌های target باشد (یک مسیر در هر خط):

```csv
/Users/name/path/to/video1.mp4
/Users/name/path/to/video2.mp4
/Users/name/path/to/video3.mp4
```

یا با header:

```csv
target_path
/Users/name/path/to/video1.mp4
/Users/name/path/to/video2.mp4
```

### نکات مهم:
- مسیرها می‌توانند مطلق یا نسبی باشند
- مسیرهای نسبی نسبت به محل فایل CSV محاسبه می‌شوند
- فقط فایل‌هایی که وجود دارند پردازش می‌شوند
- header به صورت خودکار تشخیص داده می‌شود

## 🔧 تغییرات فنی

### فایل‌های تغییر یافته:

1. **`facefusion/filesystem.py`**
   - اضافه شدن تابع `resolve_csv_file_list()` برای پارس فایل CSV

2. **`facefusion/uis/components/facefusion_simple.py`** (جدید)
   - کامپوننت UI برای پردازش دسته‌ای CSV
   - مدیریت پردازش چندین فایل
   - نمایش پیشرفت و نتایج

3. **`facefusion/uis/layouts/default.py`**
   - اضافه شدن کامپوننت facefusion_simple به layout

### ویژگی‌های پیاده‌سازی شده:

- **پارسر CSV هوشمند**: تشخیص خودکار delimiter و header
- **مدیریت trim_frame**: reset برای هر ویدیو به صورت جداگانه
- **Sync تنظیمات**: همه تنظیمات UI قبل از پردازش sync می‌شوند
- **مدیریت خطا**: نمایش خطاهای واضح برای فایل‌های گم‌شده

## 🚀 اجرای برنامه

```bash
python facefusion.py run
```

سپس در UI:
1. تنظیمات را انجام دهید
2. Source و Output را انتخاب کنید
3. CSV را آپلود کنید
4. پردازش را شروع کنید

## 📝 مثال استفاده

```bash
# ایجاد فایل CSV
cat > targets.csv << EOF
/path/to/video1.mp4
/path/to/video2.mp4
/path/to/video3.mp4
EOF

# اجرای برنامه
python facefusion.py run
```

## ⚠️ نکات مهم

- **ترتیب مهم است**: ابتدا تنظیمات را انجام دهید، سپس CSV را آپلود کنید
- **trim_frame**: برای پردازش دسته‌ای، trim_frame به صورت خودکار reset می‌شود تا همه ویدیوها کامل پردازش شوند
- **نام فایل‌های خروجی**: به صورت خودکار بر اساس نام فایل target + index ایجاد می‌شوند

## 🔗 لینک‌ها

- Repository اصلی: https://github.com/facefusion/facefusion
- این Repository: https://github.com/nersi55/facefusion3

## 📄 License

همانند پروژه اصلی FaceFusion

