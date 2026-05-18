from playwright.sync_api import sync_playwright
import os


def post_to_facebook(
    image_path,
    caption,
    user_data_dir,
    profile_directory,
    logger=None
):

    if not os.path.exists(image_path):
        raise FileNotFoundError("Không tìm thấy tệp ảnh!")

    def log(message):
        if logger:
            logger.info(f"   [Bot Đăng Bài] {message}")
        else:
            print(message)

    absolute_user_data_dir = os.path.abspath(user_data_dir)

    with sync_playwright() as p:

        browser = p.chromium.launch_persistent_context(
            user_data_dir=absolute_user_data_dir,
            channel="msedge",
            headless=False,
            slow_mo=300,
            args=[
                f"--profile-directory={profile_directory}",
                "--disable-blink-features=AutomationControlled"
            ]
        )

        page = browser.new_page()

        try:

            # =========================
            # MỞ FACEBOOK
            # =========================
            log("Đang mở Facebook...")

            page.goto(
                "https://www.facebook.com/",
                wait_until="domcontentloaded"
            )

            page.wait_for_timeout(5000)

            # =========================
            # ĐÓNG CÁC BẢNG POPUP XUẤT HIỆN BAN ĐẦU
            # =========================
            try:
                not_now = page.locator("text=Not now")

                if not_now.is_visible():
                    pass
                else:
                    not_now.click(timeout=3000)

            except:
                pass

            # =========================
            # MỞ KHUNG TẠO BÀI VIẾT
            # =========================
            log("Đang mở khung tạo bài viết...")

            opened = False

            trigger_selectors = [
                "text=Photo/video",
                "text=Ảnh/video",
                "text=What's on your mind",
                "text=Bạn đang nghĩ gì thế"
            ]

            for selector in trigger_selectors:
                try:
                    page.locator(selector).first.click(timeout=5000)
                    opened = True
                    break
                except:
                    continue

            if not opened:
                raise Exception("Không thể mở khung tạo bài viết Facebook")

            page.wait_for_timeout(5000)

            # =========================
            # TẢI HÌNH ẢNH LÊN
            # =========================
            log("Đang tải ảnh lên...")

            file_input = page.locator("input[type='file']").first

            file_input.set_input_files(image_path)

            log("Đang chờ Facebook xử lý hình ảnh...")

            page.wait_for_selector(
                "div[data-lexical-editor='true']",
                timeout=30000
            )

            page.wait_for_timeout(5000)

            # =========================
            # ĐỊNH VỊ BỘ SOẠN THẢO (EDITOR)
            # =========================
            log("Đang tìm bộ soạn thảo Lexical...")

            editor = page.locator(
                "div[data-lexical-editor='true']:visible"
            ).last

            editor.wait_for(timeout=30000)

            # =========================
            # CHÈN NỘI DUNG CAPTION
            # =========================
            log("Đang tiến hành chèn nội dung bài viết...")

            page.evaluate("""
            (text) => {

                const editors = document.querySelectorAll(
                    "div[data-lexical-editor='true']"
                );

                const editor = editors[editors.length - 1];

                if (!editor) {
                    return false;
                }

                editor.focus();

                editor.innerHTML = "";

                const p = document.createElement("p");

                p.textContent = text;

                editor.appendChild(p);

                editor.dispatchEvent(
                    new InputEvent('input', {
                        bubbles: true,
                        cancelable: true,
                        inputType: 'insertText',
                        data: text
                    })
                );

                return true;
            }
            """, caption)

            page.wait_for_timeout(3000)

            # =========================
            # TÌM NÚT ĐĂNG (POST BUTTON)
            # =========================
            log("Đang tìm kiếm nút Đăng bài...")

            post_button = page.locator("""
                button:has-text('Post'),
                button:has-text('Đăng'),
                div[aria-label='Post'],
                div[aria-label='Đăng'],
                [role='button']:has-text('Post'),
                [role='button']:has-text('Đăng')
            """).last

            post_button.wait_for(timeout=30000)

            # =========================
            # BẤM NÚT ĐĂNG
            # =========================
            log("Đang tiến hành xuất bản bài viết...")

            post_button.click(force=True)

            page.wait_for_timeout(10000)

            log("Đăng bài viết lên Timeline thành công!")

            browser.close()

            return True

        except Exception as e:

            browser.close()

            raise Exception(f"Đăng bài lên Facebook thất bại: {str(e)}")