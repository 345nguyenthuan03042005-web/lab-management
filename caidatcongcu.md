python --version
py -0p
node -v
npm -v
git --version
mysql --version
docker --version



New-Item -ItemType Directory -Force `
  -Path "D:\12DHCNPM3\PPPTPMHDT\lab_management"

Set-Location "D:\12DHCNPM3\PPPTPMHDT\lab_management"

git init




**--Tạo cấu trúc thư mục nền tảng:**

$directories = @(
    "backend",
    "frontend",
    "database\schema",
    "database\seed",
    "database\verification",
    "docs\architecture",
    "docs\database",
    "docs\api",
    "docs\testing",
    "infrastructure\docker",
    "infrastructure\scripts"
)

foreach ($directory in $directories) {
    New-Item -ItemType Directory -Force -Path $directory
}



code .




**--Khởi tạo Backend**

Set-Location "D:\12DHCNPM3\PPPTPMHDT\lab_management"
Get-ChildItem


New-Item -ItemType Directory -Force -Path "D:\12DHCNPM3\LAB_MANAGEMENT"
Set-Location "D:\12DHCNPM3\LAB_MANAGEMENT"

**--Ưu tiên Python 3.11**

Set-Location "D:\12DHCNPM3\PPPTPMHDT\lab_management"

py -3.11 -m venv .venv

.\.venv\Scripts\Activate.ps1

python --version
python -m pip install --upgrade pip


**Cài đặt các thư viện:**

python -m pip install -r backend/requirements.txt **hoặc** python -m pip install -r requirements.txt

**Khởi tạo dự án Django**

django-admin startproject config .

**Sau đó tạo các ứng dụng theo từng nhóm nghiệp vụ:**

python manage.py startapp core
python manage.py startapp accounts
python manage.py startapp organization
python manage.py startapp laboratories
python manage.py startapp equipment
python manage.py startapp bookings
python manage.py startapp borrowings
python manage.py startapp maintenance
python manage.py startapp notifications
python manage.py startapp audit
python manage.py startapp analytics
