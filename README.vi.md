# PC-Free - Hướng dẫn chạy Windows 10 bằng trình duyệt

PC-Free giúp bạn chạy môi trường Windows 10 hoàn chỉnh trong trình duyệt bằng GitHub Codespaces và Docker. Bạn không cần cài Windows hoặc máy tính mạnh.

[![GitHub stars](https://img.shields.io/github/stars/iahrung/pc-free?style=social)](https://github.com/iahrung/pc-free/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/iahrung/pc-free?style=social)](https://github.com/iahrung/pc-free/network/members)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Ngôn ngữ:** [🇬🇧 English](README.md) • **🇻🇳 Tiếng Việt**

---

## PC-Free là gì?

PC-Free là dự án mã nguồn mở cho phép truy cập Windows 10 qua trình duyệt web. Dự án sử dụng Docker để chạy máy ảo trong GitHub Codespaces.

Ưu điểm:

- Hoàn toàn miễn phí, không phí đăng ký hoặc chi phí ẩn.
- Chạy trên trình duyệt, không cần cài đặt Windows trên máy.
- Dữ liệu được lưu trong volume Docker khi container khởi động lại.
- Chỉ cần tài khoản GitHub và kết nối internet ổn định.

---

## Yêu cầu

### Khi sử dụng GitHub Codespaces

- Tài khoản GitHub.
- Trình duyệt hiện đại: Chrome 90+, Firefox 88+, Edge 90+ hoặc Safari 14+.
- Ít nhất 10 GB dung lượng trống cho Codespace.
- Kết nối internet; khuyến nghị 2 Mbps trở lên.

### Khi chạy Docker trên máy

- Docker Engine 20.10 trở lên.
- Ít nhất 20 GB dung lượng trống.
- Ít nhất 8 GB RAM; khuyến nghị 16 GB.
- Linux cần hỗ trợ KVM. Windows cần Hyper-V.

---

## Khởi động nhanh bằng GitHub Codespaces

1. Mở trang GitHub của dự án: [iahrung/PC-Free](https://github.com/iahrung/pc-free).
2. Chọn **Fork** để tạo bản sao vào tài khoản của bạn.
3. Trong kho lưu trữ đã fork, chọn **Code** → **Codespaces** → **Create codespace on main**.
4. Chờ Codespace cấu hình và khởi động xong, sau đó mở Terminal.

### Tự động cấu hình và khởi chạy

Trong Terminal của Codespace, chạy:

```bash
python3 setup-pc-free.py
```

Script sẽ kiểm tra dung lượng `/tmp`, cấu hình Docker dùng `/tmp/docker-data` nếu cần, tạo `windows10.yml` và `.env`, rồi khởi chạy Windows ở chế độ nền. Script yêu cầu quyền `sudo` khi cần sửa cấu hình Docker và sao lưu cấu hình cũ trước khi thay đổi.

Nếu script báo cần khởi động lại Codespace, hãy chọn **Codespaces: Restart Codespace** trong Command Palette. Khi Terminal Bash mở lại, script sẽ tự chạy tiếp một lần. Nếu không tự chạy, hãy chạy lại `python3 setup-pc-free.py`. Khi được hỏi, nhập tên đăng nhập và mật khẩu Windows; mật khẩu được lưu trong `.env`, tệp này được đặt quyền riêng tư và thêm vào `.gitignore`.

Sau khi khởi chạy, mở tab **Ports**, tìm cổng `8006` và mở địa chỉ được chuyển tiếp.

Nếu muốn cấu hình thủ công, tiếp tục các bước bên dưới.

---

## Cấu hình Docker

### 1. Kiểm tra dung lượng ổ đĩa

```bash
df -h
```

Trong ví dụ dưới đây:

```text
/dev/sdb1        44G  2.8G   39G   7% /tmp
overlay          32G   12G   19G  38% /
/dev/root        29G   15G   14G  52% /vscode
```

Phân vùng `/dev/sdb1` được gắn tại `/tmp` và còn 39 GB, nên đây là vị trí phù hợp để lưu dữ liệu Docker. Hãy chọn phân vùng còn nhiều dung lượng trống nhất trong kết quả `df -h` của máy bạn. Không nhất thiết phải dùng chính xác `/dev/sdb1`; hãy dựa theo cột `Mounted on` (ví dụ `/tmp`) thay cho tên thiết bị.

### 2. Tạo thư mục dữ liệu Docker

```bash
sudo mkdir -p /tmp/docker-data
```

### 3. Đặt thư mục dữ liệu cho Docker

```bash
sudo nano /etc/docker/daemon.json
```

Thêm cấu hình sau:

```json
{
  "data-root": "/tmp/docker-data"
}
```

### 4. Khởi động lại Codespace

Mở Command Palette bằng `Ctrl/Cmd + Shift + P`, chọn **Codespaces: Restart Codespace**. Sau đó mở Terminal và kiểm tra:

```bash
docker info
```

Trong kết quả, `Docker Root Dir` phải hiển thị `/tmp/docker-data`.

---

## Tạo tệp `windows10.yml`

Tạo tệp `windows10.yml` trong thư mục gốc của Codespace:

```yaml
services:
  windows:
    image: dockurr/windows
    container_name: windows
    environment:
      VERSION: "10"
      USERNAME: ${WINDOWS_USERNAME}
      PASSWORD: ${WINDOWS_PASSWORD}
      RAM_SIZE: "10G"
      CPU_CORES: "4"
    cap_add:
      - NET_ADMIN
    ports:
      - "8006:8006"
      - "3389:3389/tcp"
    volumes:
      - /tmp/docker-data:/mnt/disco1
      - windows-data:/mnt/windows-data
    devices:
      - "/dev/kvm:/dev/kvm"
      - "/dev/net/tun:/dev/net/tun"
    stop_grace_period: 2m
    restart: always

volumes:
  windows-data:
```

---

## Tạo tệp `.env`

Tạo tệp `.env` trong thư mục gốc:

```ini
WINDOWS_USERNAME=TenDangNhapWindows
WINDOWS_PASSWORD=MatKhauWindows
```

Không commit tệp `.env` lên GitHub. Thêm tệp này vào `.gitignore`:

```bash
echo ".env" >> .gitignore
```

---

## Khởi động Windows

Khởi động lần đầu:

```bash
docker-compose -f windows10.yml up
```

Sau khi container khởi động, truy cập cổng `8006` bằng Codespaces:

1. Chọn tab **Ports** bên dưới Terminal.
2. Tìm cổng `8006`.
3. Chọn biểu tượng mở trình duyệt hoặc đặt chế độ **Private**/**Public** phù hợp.

Để khởi động trong nền:

```bash
docker-compose -f windows10.yml up -d
```

Để dừng máy Windows:

```bash
docker stop windows
```

Để khởi động lại máy:

```bash
docker start windows
```

---

## Lệnh Docker thường dùng

```bash
# Xem container đang chạy
docker ps

# Xem nhật ký container
docker logs windows

# Theo dõi nhật ký theo thời gian thực
docker logs -f windows

# Khởi động lại container
docker restart windows

# Xóa container và tạo lại container
docker-compose -f windows10.yml down
docker-compose -f windows10.yml up -d

# Xem dung lượng Docker đang sử dụng
docker system df
```

---

## Khắc phục sự cố

### Container không khởi động

- Chạy lại `docker info` và xác nhận `Docker Root Dir` là `/tmp/docker-data`.
- Khởi động lại Codespace sau khi sửa `/etc/docker/daemon.json`.
- Kiểm tra cấu trúc tệp `windows10.yml` và `.env`.
- Chạy `docker logs windows` để xem lỗi.

### Không truy cập được cổng 8006

- Kiểm tra container có đang chạy bằng `docker ps`.
- Xác nhận cổng `8006` đã xuất hiện trong tab **Ports**.
- Đặt chế độ hiển thị cổng thành **Private** hoặc **Public** phù hợp.
- Thử mở lại cổng bằng nút **Forwarded Address**.

### Không có quyền truy cập `/dev/kvm`

- GitHub Codespaces đã được cấu hình sẵn cho dự án.
- Với Docker trên máy Linux, cần kích hoạt KVM và đảm bảo người dùng thuộc nhóm phù hợp.

### Không đủ dung lượng hoặc RAM

- Xóa container không cần thiết bằng `docker system prune`.
- Giảm `RAM_SIZE` trong `windows10.yml`, ví dụ từ `"10G"` xuống `"6G"`.
- Chỉ giữ lại các container/dịch vụ thực sự cần thiết.

---

## Đóng góp

Mọi đóng góp đều được hoan nghênh:

- [Báo lỗi](https://github.com/iahrung/pc-free/issues)
- [Thảo luận tính năng](https://github.com/iahrung/pc-free/discussions)
- [Xem hướng dẫn đóng góp](https://github.com/iahrung/pc-free/blob/main/CONTRIBUTING.md)

---

Quay lại [README bằng tiếng Anh](README.md).
