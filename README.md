#  Analysis of Music Trends on Spotify

Dự án phân tích xu hướng và đặc trưng âm nhạc trên Spotify nhằm tìm hiểu các yếu tố ảnh hưởng đến độ phổ biến (*Popularity*) của bài hát, xu hướng âm nhạc qua các năm và thói quen thưởng thức của người nghe.

---

##  Tổng quan dự án (Project Overview)

Dự án tập trung khai thác bộ dữ liệu từ Spotify bao gồm thông tin chi tiết về bài hát, nghệ sĩ cùng các chỉ số âm thanh đặc trưng (*Audio Features* như `danceability`, `energy`, `valence`, `tempo`,...).

### Mục tiêu chính:
* **Phân tích đặc trưng âm thanh:** Tìm hiểu mối liên hệ giữa các chỉ số như độ sôi động (*energy*), độ bắt nhịp (*danceability*) với mức độ yêu thích của người nghe.
* **Xu hướng theo thời gian:** Phân tích sự thay đổi trong thị hiếu âm nhạc qua các năm và xu hướng độ dài bài hát (*duration*).
* **Xây dựng Dashboard:** Trực quan hóa dữ liệu trên Power BI/Tableau giúp đưa ra cái nhìn tổng quan và các nhận định kinh doanh (*Business Insights*).

---

##  Cấu trúc thư mục (Project Structure)

```text
spotify-trend-analysis/
├── data/
│   ├── raw/                  # File dữ liệu thô gốc (chưa chỉnh sửa)
│   └── processed/            # File dữ liệu sạch dùng cho Power BI Dashboard
├── notebooks/
│   ├── 01_data_cleaning.ipynb # Làm sạch, xử lý dữ liệu & Feature Engineering
│   ├── 02_eda_analysis.ipynb # Phân tích khám phá dữ liệu (EDA) & Trực quan hóa
│   └── 03_dashboard.ipynb    # Dashboard dựng từ file dữ liệu đã làm sạch
├── dashboards/
│   ├── build_dashboard.py              # Code Python tạo dashboard
│   ├── spotify_dashboard_overview.png  # Trang 1: Tổng quan & độ phổ biến
│   ├── spotify_dashboard_audio.png     # Trang 2: Đặc trưng âm thanh
│   ├── spotify_dashboard.pdf           # Cả 2 trang trong 1 file PDF
│   └── screenshots/                    # Từng biểu đồ riêng lẻ (PNG)
├── .gitignore                # Khai báo loại bỏ file rác, venv, checkpoint
├── requirements.txt          # Danh sách các thư viện Python sử dụng trong dự án
└── README.md                 # Giới thiệu dự án
```

---

##  Dashboard

Dashboard được tạo bằng Python (pandas + matplotlib) từ file `data/processed/spotify_tracks_cleaned.csv`.

```bash
pip install -r requirements.txt
python dashboards/build_dashboard.py                        # toàn bộ dữ liệu
python dashboards/build_dashboard.py --genres pop k-pop edm # chỉ một số thể loại
python dashboards/build_dashboard.py --show                 # mở cửa sổ xem trực tiếp
```

Hoặc mở `notebooks/03_dashboard.ipynb` và chạy lần lượt từng cell.

**Trang 1 – Tổng quan & Độ phổ biến:** thẻ KPI (số bài hát, nghệ sĩ, thể loại, popularity TB, thời lượng TB, % bài phổ biến cao), phân bố popularity, top 10 thể loại và nghệ sĩ, popularity theo nhóm thời lượng, explicit vs non-explicit, tỷ trọng nhóm độ phổ biến.

**Trang 2 – Đặc trưng âm thanh:** tương quan từng đặc trưng với popularity, so sánh chân dung âm thanh nhóm phổ biến Cao vs Thấp, popularity theo mức danceability/energy/valence, heatmap đặc trưng của các thể loại phổ biến nhất.

![Dashboard tổng quan](dashboards/spotify_dashboard_overview.png)
![Dashboard đặc trưng âm thanh](dashboards/spotify_dashboard_audio.png)

