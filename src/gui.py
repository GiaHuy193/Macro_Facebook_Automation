import customtkinter as ctk
import threading
import json
import time
from src.custom_logger import setup_logger
from src.ai_generator import generate_image
from src.fb_macro import post_to_facebook

class AutomationGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Hệ thống Tự động hóa Facebook đa tài khoản")
        self.geometry("750x550")
        ctk.set_appearance_mode("dark")
        
        # --- CẤU HÌNH SỰ KIỆN ĐIỀU KHIỂN LUỒNG ---
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.pause_event.set() # Trạng thái ban đầu: True (Không tạm dừng)
        
        # Cấu hình lưới giao diện (Grid)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        
        # Tiêu đề chính (Header)
        self.lbl_title = ctk.CTkLabel(self, text="HỆ THỐNG TỰ ĐỘNG ĐĂNG BÀI FACEBOOK NHIỀU TÀI KHOẢN", font=("Arial", 16, "bold"), text_color="#1877F2")
        self.lbl_title.grid(row=0, column=0, padx=20, pady=20, sticky="ew")
        
        # Khung điều khiển (Action Frame)
        self.frame_control = ctk.CTkFrame(self)
        self.frame_control.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        
        # --- HỆ THỐNG NÚT BẤM ĐIỀU KHIỂN ---
        self.btn_run = ctk.CTkButton(self.frame_control, text="BẮT ĐẦU", command=self.trigger_macro_thread, fg_color="#1877F2", hover_color="#145db2", font=("Arial", 13, "bold"), width=120)
        self.btn_run.pack(side="left", padx=15, pady=15)
        
        self.btn_pause = ctk.CTkButton(self.frame_control, text="TẠM DỪNG", command=self.toggle_pause, fg_color="#F59E0B", hover_color="#D97706", font=("Arial", 13, "bold"), width=120, state="disabled")
        self.btn_pause.pack(side="left", padx=15, pady=15)
        
        self.btn_stop = ctk.CTkButton(self.frame_control, text="DỪNG", command=self.trigger_stop, fg_color="#E02424", hover_color="#C81E1E", font=("Arial", 13, "bold"), width=120, state="disabled")
        self.btn_stop.pack(side="left", padx=15, pady=15)
        
        # Khung hiển thị nhật ký chạy (Logging Display Panel)
        self.txt_log = ctk.CTkTextbox(self, state="disabled", font=("Courier New", 12), fg_color="#1e1e1e", text_color="#f1f1f1")
        self.txt_log.grid(row=2, column=0, padx=20, pady=20, sticky="nsew")
        
        # Khởi tạo Custom Logger đẩy dữ liệu vào TextBox
        self.logger = setup_logger(self.txt_log)
        self.logger.info("Hệ thống khởi tạo thành công. Sẵn sàng thực thi.")

    # --- CÁC HÀM XỬ LÝ LOGIC ĐIỀU KHIỂN ---
    def toggle_pause(self):
        if self.pause_event.is_set(): # Đang chạy bình thường -> Chuyển sang Tạm dừng
            self.pause_event.clear()
            self.btn_pause.configure(text="TIẾP TỤC", fg_color="#10B981", hover_color="#059669") # Chuyển sang màu xanh lá
            self.logger.info("⏸️ HỆ THỐNG TẠM DỪNG. Đang chờ người dùng bấm Tiếp tục...")
        else: # Đang tạm dừng -> Kích hoạt chạy tiếp
            self.pause_event.set()
            self.btn_pause.configure(text="TẠM DỪNG", fg_color="#F59E0B", hover_color="#D97706") # Trả về màu cam ban đầu
            self.logger.info("▶️ HỆ THỐNG TIẾP TỤC. Đang tiếp tục chạy luồng...")

    def trigger_stop(self):
        self.stop_event.set()
        self.pause_event.set() # Giải phóng luồng nếu vô tình bấm dừng lúc đang tạm dừng nhằm thoát luồng an toàn
        self.btn_stop.configure(state="disabled")
        self.btn_pause.configure(state="disabled")
        self.logger.info("🛑 ĐÃ GỬI TÍN HIỆU DỪNG HẲN. Sẽ dừng lại sau khi hoàn thành bước hiện tại...")

    def trigger_macro_thread(self):
        # Thiết lập lại trạng thái các công tắc cho phiên chạy mới
        self.stop_event.clear()
        self.pause_event.set()
        
        # Cập nhật trạng thái bật/tắt của các nút bấm trên giao diện
        self.btn_run.configure(state="disabled")
        self.btn_pause.configure(state="normal", text="TẠM DỪNG", fg_color="#F59E0B")
        self.btn_stop.configure(state="normal")
        self.txt_log.delete("1.0", "end") # Xóa sạch hộp log cũ cho thoáng mắt
        
        # Đẩy tiến trình công việc sang luồng phụ (Worker Thread) để bảo vệ giao diện không bị treo cứng
        worker = threading.Thread(target=self.execute_macro_workflow)
        worker.daemon = True
        worker.start()

    def execute_macro_workflow(self):
        try:
            with open("config/settings.json", "r", encoding="utf-8") as f:
                config = json.load(f)
            
            api_key = config.get("api_key")
            profiles = config.get("profiles", [])
            delay_time = config.get("delay_between_profiles", 10)
            
            self.logger.info(f"=== ĐANG KHỞI TẠO TIẾN TRÌNH CHO {len(profiles)} TÀI KHOẢN ===")
            
            for index, profile in enumerate(profiles, start=1):
                # 1. Kiểm tra trạng thái TẠM DỪNG trước khi nạp tài khoản mới
                self.pause_event.wait() 
                
                # 2. Kiểm tra trạng thái DỪNG HẲN trước khi nạp tài khoản mới
                if self.stop_event.is_set():
                    self.logger.info("🛑 Tiến trình đã bị hủy bởi người dùng. Đang thoát vòng lặp.")
                    break
                
                acc_name = profile.get("account_name")
                self.logger.info(f"\n---> ĐANG XỬ LÝ TÀI KHOẢN [{index}/{len(profiles)}]: {acc_name}")
                
                try:
                    self.logger.info(f"[{acc_name}] Đang yêu cầu khởi tạo hình ảnh từ Mô hình AI...")
                    img_path, context = generate_image(api_key, profile.get("base_prompt"), acc_name)
                    
                    # Kiểm tra bộ ngắt dòng phòng trường hợp nút STOP được bấm lúc đang sinh ảnh AI
                    if self.stop_event.is_set(): break 
                    
                    self.logger.info(f"[{acc_name}] Đang khởi chạy môi trường trình duyệt mô phỏng...")
                    caption = f"Today's vibe: {context}. Wishing everyone an exceptional day! 🌟"
                    
                    # Gọi hàm Macro đăng bài tự động
                    post_to_facebook(
                        image_path=img_path,
                        caption=caption,
                        user_data_dir=profile.get("user_data_dir"),
                        profile_directory=profile.get("profile_directory"),
                        logger=self.logger 
                    )
                    
                    self.logger.info(f"[{acc_name}] ĐĂNG BÀI THÀNH CÔNG: Nội dung đã hiển thị trên Timeline.")
                    
                except Exception as e:
                    self.logger.error(f"[{acc_name}] TIẾN TRÌNH THẤT BẠI: {str(e)}. Bỏ qua tài khoản này.")
                
                # Cơ chế nghỉ Cooldown thông minh giữa các tài khoản
                if index < len(profiles) and not self.stop_event.is_set():
                    self.logger.info(f"Đang nghỉ đếm ngược {delay_time} giây trước khi chuyển đổi...")
                    
                    # Chia nhỏ thời gian chờ thành các block 1 giây để lắng nghe nút STOP/PAUSE lập tức
                    for _ in range(delay_time):
                        if self.stop_event.is_set():
                            break
                        self.pause_event.wait() # Treo im lìm tại đây nếu nút PAUSE được kích hoạt
                        time.sleep(1)
                    
            if not self.stop_event.is_set():
                self.logger.info("\n=== TOÀN BỘ LOẠT TÀI KHOẢN ĐÃ ĐƯỢC XỬ LÝ XONG ===")
            
        except Exception as system_error:
            self.logger.error(f"Lỗi hệ thống nghiêm trọng gây sập luồng: {str(system_error)}")
        finally:
            # Khôi phục trạng thái ban đầu cho hệ thống nút bấm khi kết thúc tiến trình
            self.btn_run.configure(state="normal")
            self.btn_pause.configure(state="disabled", text="TẠM DỪNG", fg_color="#F59E0B")
            self.btn_stop.configure(state="disabled")