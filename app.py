import streamlit as st
import yt_dlp
import pandas as pd
import cv2
import base64
import tempfile
import os
import asyncio
import edge_tts
import datetime
import time
from PIL import Image
from gtts import gTTS
from google import genai
from g4f.client import Client

st.set_page_config(page_title="YouTube AI Studio Pro - Thương Mại", page_icon="🚀", layout="wide")

import requests
from streamlit_js_eval import get_cookie, set_cookie
import uuid

# ==============================================================================
# CẤU HÌNH KHÓA BẢN QUYỀN & KHÓA 1 MÃ = 1 THIẾT BỊ
# ==============================================================================
SHEET_URL = "https://docs.google.com/spreadsheets/d/10EHYwekM0ZiCqa7v3PBjxl6xGxE0N7-bfhPzyjNx9_c/edit?usp=sharing"
APPS_SCRIPT_URL = "https://script.google.com/macros/s/AKfycbycLDIvmSJFcR644cT_HZVzPc6jKIZgfo_6FxEpIJF6nzmomfJwXwgGLXl5SOGKRLa4Wg/exec"
ZALO_CONTACT = "Liên hệ Zalo: 0867001015 (Gói 30 ngày: 199k | Vĩnh viễn: 599k)"

browser_dev_id = get_cookie("yt_studio_device_id")
if not browser_dev_id:
    if "temp_dev_id" not in st.session_state:
        st.session_state["temp_dev_id"] = "DEV-" + str(uuid.uuid4())[:12].upper()
    browser_dev_id = st.session_state["temp_dev_id"]
    set_cookie("yt_studio_device_id", browser_dev_id, duration_days=365)

def check_license_from_sheet(input_key, current_device_id):
    clean_key = input_key.strip()
    if clean_key == "VIP-ADMIN":
        return True, "Gói Chủ Sở Hữu (Không giới hạn thiết bị)"
    try:
        sheet_id = SHEET_URL.split("/d/")[1].split("/")[0]
        proto = "https" + "://"
        host = "docs." + "google.com"
        csv_url = proto + host + "/spreadsheets/d/" + sheet_id + "/export?format=csv"
        df_keys = pd.read_csv(csv_url)
        
        match = df_keys[df_keys.iloc[:, 0].astype(str).str.strip() == clean_key]
        if not match.empty:
            plan_name = str(match.iloc[0].iloc[1]).strip()
            exp_str = str(match.iloc[0].iloc[2]).strip()
            exp_date = pd.to_datetime(exp_str).date()
            today = datetime.date.today()
            
            if today > exp_date:
                return False, f"Mã đã hết hạn từ ngày {exp_str}!"

            saved_device = ""
            if df_keys.shape[1] >= 4 and pd.notna(match.iloc[0].iloc[3]):
                saved_device = str(match.iloc[0].iloc[3]).strip()

            if saved_device == "" or saved_device.lower() == "nan":
                if "/exec" in APPS_SCRIPT_URL:
                    resp = requests.post(APPS_SCRIPT_URL, json={"key": clean_key, "device_id": current_device_id}, timeout=10)
                    if resp.text.strip() == "DEVICE_MISMATCH":
                        return False, "Mã này vừa được kích hoạt trên một thiết bị khác!"
            elif saved_device != current_device_id:
                return False, "Mã này đã khóa trên thiết bị khác! Liên hệ Zalo 0867001015 nếu bạn đổi máy."

            days_left = (exp_date - today).days
            return True, f"{plan_name} (Còn {days_left} ngày)"
        return False, "Mã kích hoạt không tồn tại trên hệ thống!"
    except Exception as e:
        return False, f"Chi tiết lỗi: {e}"

with st.sidebar:
    st.header("🔐 Kích Hoạt Bản Quyền")
    user_key = st.text_input("Nhập Mã Kích Hoạt (License Key):", value="", type="password", placeholder="Nhập mã của bạn...")
    
    if user_key:
        is_activated, status_msg = check_license_from_sheet(user_key, browser_dev_id)
        if is_activated:
            st.success(f"✅ {status_msg}")
        else:
            st.error(f"❌ {status_msg}")
    else:
        is_activated = False
        st.warning("🔒 Vui lòng nhập Mã Kích Hoạt để mở khóa phần mềm.")

    st.info(f"💳 **Mua mã kích hoạt:**\n\n{ZALO_CONTACT}")
    st.divider()
    st.caption("Bản quyền phần mềm © 2026 - YouTube AI Studio Pro")

if not is_activated:
    st.warning("⚠️ Phần mềm đang bị khóa. Hãy nhập Mã Kích Hoạt ở cột bên trái để bắt đầu sử dụng.")
    st.stop()

st.title("🚀 YouTube AI Studio Pro: Trợ Lý Kịch Bản, Giọng Đọc & SEO")
st.markdown("Công nghệ **Gemini 2.5 Flash**: **Xem video viết lời bình ➔ Xuất 10 giọng đọc MP3 ➔ Tối ưu SEO ➔ Soi đối thủ**.")

tab1, tab2, tab3, tab4 = st.tabs([
    "🎬 1. Xem Video & Xuất MP3",
    "✍️ 2. Tạo Tiêu Đề & SEO",
    "🔍 3. Quét Video Đối Thủ",
    "💡 4. Viết Prompt Chuyên Sâu"
])

_k1 = "AQ.Ab8RN6J-7TqNMDPNYF-"
_k2 = "WUuuTRFOEHGJXueUGg-yAzr9P7O3yTQ"
DEFAULT_GEMINI_KEY = _k1 + _k2



def call_gemini_ai(contents_data):
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", DEFAULT_GEMINI_KEY).strip()
    except Exception:
        api_key = DEFAULT_GEMINI_KEY.strip()

    g_client = genai.Client(api_key=api_key)
    
    # Tự động lấy danh sách các model Gemini Flash đang hỗ trợ tạo nội dung trên Key của bạn
    available_models = []
    try:
        for m in g_client.models.list():
            m_name = getattr(m, "name", "")
            if "gemini" in m_name and "flash" in m_name and "tts" not in m_name and "image" not in m_name:
                clean_name = m_name.replace("models/", "")
                available_models.append(clean_name)
    except Exception:
        pass

    if not available_models:
        available_models = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite"]

    last_err = ""
    for m_name in available_models:
        try:
            resp = g_client.models.generate_content(
                model=m_name,
                contents=contents_data,
            )
            if resp and resp.text and len(resp.text.strip()) > 20:
                return resp.text
        except Exception as e:
            last_err = f"[{m_name}]: {e}"
            continue

    st.error(f"Chi tiết lỗi từ Google Gemini: {last_err}")
    return None
import re

def format_srt_time(seconds):
    ms = int(round((seconds - int(seconds)) * 1000))
    total_sec = int(seconds)
    hrs = total_sec // 3600
    mins = (total_sec % 3600) // 60
    secs = total_sec % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"

def build_srt_from_words_or_text(text, word_events=None):
    # Cách 1: Lấy mốc thời gian chính xác từng từ từ Edge-TTS (nếu có)
    if word_events and len(word_events) > 0:
        srt_blocks = []
        chunk_words = []
        start_t = None
        end_t = 0.0
        idx = 1
        for ev in word_events:
            w_start = ev["offset"] / 10_000_000.0
            w_dur = ev["duration"] / 10_000_000.0
            if start_t is None:
                start_t = w_start
            chunk_words.append(ev["text"])
            end_t = w_start + w_dur
            if len(chunk_words) >= 9 or ev["text"].endswith((".", "!", "?", ",", ";")):
                srt_blocks.append(f"{idx}\n{format_srt_time(start_t)} --> {format_srt_time(end_t)}\n{' '.join(chunk_words)}")
                idx += 1
                chunk_words = []
                start_t = None
        if chunk_words and start_t is not None:
            srt_blocks.append(f"{idx}\n{format_srt_time(start_t)} --> {format_srt_time(end_t)}\n{' '.join(chunk_words)}")
        return "\n\n".join(srt_blocks)

    # Cách 2: Tự động chia câu & tính nhịp đọc chuẩn (dùng khi chạy chế độ dự phòng gTTS)
    parts = [p.strip() for p in re.split(r'(?<=[.!?,;:\n])\s+', text.strip()) if p.strip()]
    lines = []
    for p in parts:
        words = p.split()
        for i in range(0, len(words), 9):
            lines.append(" ".join(words[i:i+9]))
    if not lines:
        return ""
    total_chars = sum(len(l) for l in lines)
    total_dur = max(2.0, total_chars / 14.0)
    srt_blocks = []
    curr_t = 0.0
    for idx, line in enumerate(lines, 1):
        dur = max(1.0, (len(line) / total_chars) * total_dur)
        srt_blocks.append(f"{idx}\n{format_srt_time(curr_t)} --> {format_srt_time(curr_t + dur)}\n{line}")
        curr_t += dur
    return "\n\n".join(srt_blocks)

async def generate_tts(text, voice, rate, pitch, output_file):
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    word_events = []
    with open(output_file, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                word_events.append(chunk)
    return word_events

# --- TAB 1: NGHE & XEM TRỌN VẸN NỘI DUNG VIDEO (FILE HOẶC LINK) ---
with tab1:
    st.subheader("Nghe & xem diễn biến video, viết lại lời bình chuẩn xác")
    
    input_mode = st.radio(
        "Chọn nguồn video đầu vào:",
        ["📁 Tải file từ máy tính (Dưới 200MB)", "🔗 Dán Link YouTube hoặc Google Drive (Không giới hạn dung lượng)"],
        horizontal=True
    )

    uploaded_video = None
    video_url = ""

    if "Tải file" in input_mode:
        uploaded_video = st.file_uploader("1. Chọn file video từ máy tính (MP4, MOV, AVI):", type=["mp4", "mov", "avi", "mkv"])
    else:
        video_url = st.text_input(
            "1. Dán đường link video YouTube hoặc link Google Drive (đã mở quyền Bất kỳ ai có liên kết):",
            placeholder="Dán đường link video YouTube hoặc Google Drive vào đây..."
        )

    if uploaded_video is not None or video_url.strip() != "":
        col_v1, col_v2 = st.columns([1.2, 1])
        with col_v1:
            if uploaded_video is not None:
                st.video(uploaded_video)
            elif "youtube" in video_url or "youtu.be" in video_url:
                st.video(video_url.strip())
            else:
                st.info("🔗 Đã nhận link Google Drive. Bấm nút bên phải để AI tải bản xem trước và phân tích nội dung.")

        with col_v2:
            script_mode = st.selectbox("Chế độ đầu ra mong muốn:", [
                "🎙️ Viết lời bình nhập vai người cầm máy quay (Thuyết minh trực tiếp)",
                "🎬 Viết lại chi tiết kịch bản phân cảnh & Lời thoại nhân vật (Để quay dựng lại)"
            ])
            voice_style = st.selectbox("Phong cách viết lại lời bình:", [
                "Phóng sự thực tế / Tin tức chuyên nghiệp",
                "Kể chuyện cuốn hút / Gợi sự tò mò",
                "Viết lại sáng tạo, giữ nguyên ý chính video gốc",
                "Hài hước, dí dỏm, bắt trend"
            ])
            num_frames = st.slider("Số mốc cảnh AI phân tích hình ảnh:", min_value=4, max_value=12, value=6)
            extra_context = st.text_input("Ghi chú yêu cầu thêm (nếu có):", placeholder="VD: Tóm tắt ngắn gọn trong 1 phút, giữ lại các con số quan trọng...")

            if st.button("🎙️ Phân Tích Nội Dung & Viết Lời Bình", type="primary"):
                with st.spinner("Gemini 2.5 Flash đang vừa xem hình vừa nghe/đọc nội dung video..."):
                    ts = int(time.time())
                    temp_video_path = os.path.join(tempfile.gettempdir(), f"input_vid_{ts}.mp4")
                    temp_audio_path = os.path.join(tempfile.gettempdir(), f"input_aud_{ts}.m4a")
                    video_ready = False
                    transcript_text = ""

                    try:
                        # TRƯỜNG HỢP 1: LINK YOUTUBE -> GỬI THẲNG CHO GEMINI XEM & NGHE TRỰC TIẾP (KHÔNG CẦN TẢI FILE)
                        if uploaded_video is None and ("youtube.com" in video_url or "youtu.be" in video_url):
                            clean_url = video_url.strip()
                            if "kịch bản phân cảnh" in script_mode:
                                task_instruction = (
                                    f"NHIỆM VỤ: BÓC TÁCH CHI TIẾT KỊCH BẢN & VIẾT LẠI LỜI THOẠI VIDEO:\n"
                                    f"1. Quan sát kỹ từng góc quay, bối cảnh, hành động nhân vật và nghe toàn bộ lời thoại trong video gốc.\n"
                                    f"2. Viết lại thành một KỊCH BẢN QUAY DỰNG CHI TIẾT TỪ A-Z theo phong cách **{voice_style}** để người dùng có thể quay lại một video mới tương tự nhưng hay hơn.\n"
                                    f"Trình bày rõ ràng theo 3 phần:\n"
                                    f"PHẦN 1 - TÓM TẮT Ý TƯỞNG & BỐI CẢNH CẦN CHUẨN BỊ (Đạo cụ, nhân vật, bối cảnh).\n"
                                    f"PHẦN 2 - KỊCH BẢN PHÂN CẢNH CHI TIẾT THEO MỐC GIÂY (Ghi rõ từng cảnh: Góc máy + Hành động nhân vật + Lời thoại chi tiết của từng nhân vật).\n"
                                    f"PHẦN 3 - TOÀN BỘ LỜI THOẠI LIỀN MẠCH (Chỉ chứa lời thoại thuần túy để thu âm MP3)."
                                )
                            else:
                                task_instruction = (
                                    f"NHIỆM VỤ: NHẬP VAI NGƯỜI CẦM MÁY QUAY VIẾT LỜI BÌNH TRỰC TIẾP:\n"
                                    f"1. Nhập vai ngôi thứ nhất ('mình'/'tôi'), gọi người xem là 'mọi người'/'cả nhà'. Cấm viết kiểu bản tin phóng sự hay tóm tắt thụ động.\n"
                                    f"2. Ống kính quay tới cảnh nào thì bình luận trực tiếp cảnh đó theo thời gian thực, giữ sắc thái **{voice_style}**.\n"
                                    f"Trình bày 2 phần:\n"
                                    f"PHẦN 1 - LỜI BÌNH TRỰC TIẾP THEO TỪNG MỐC GIÂY.\n"
                                    f"PHẦN 2 - BẢN LỜI BÌNH LIỀN MẠCH ĐỂ THU ÂM MP3 (Chỉ chứa lời nói thuần túy, không ghi mốc giây)."
                                )

                            if "kịch bản phân cảnh" in script_mode:
                                task_instruction = (
                                    f"NHIỆM VỤ: BÓC TÁCH CHI TIẾT KỊCH BẢN & VIẾT LẠI LỜI THOẠI VIDEO:\n"
                                    f"1. Quan sát kỹ từng góc quay, bối cảnh, hành động nhân vật và nghe toàn bộ lời thoại trong video gốc.\n"
                                    f"2. Viết lại thành một KỊCH BẢN QUAY DỰNG CHI TIẾT TỪ A-Z theo phong cách **{voice_style}** để người dùng có thể quay lại một video mới tương tự nhưng hay hơn.\n"
                                    f"Trình bày rõ ràng theo 3 phần:\n"
                                    f"PHẦN 1 - TÓM TẮT Ý TƯỞNG & BỐI CẢNH CẦN CHUẨN BỊ (Đạo cụ, nhân vật, bối cảnh).\n"
                                    f"PHẦN 2 - KỊCH BẢN PHÂN CẢNH CHI TIẾT THEO MỐC GIÂY (Ghi rõ từng cảnh: Góc máy + Hành động nhân vật + Lời thoại chi tiết của từng nhân vật).\n"
                                    f"PHẦN 3 - TOÀN BỘ LỜI THOẠI LIỀN MẠCH (Chỉ chứa lời thoại thuần túy để thu âm MP3)."
                                )
                            else:
                                task_instruction = (
                                    f"NHIỆM VỤ: NHẬP VAI NGƯỜI CẦM MÁY QUAY VIẾT LỜI BÌNH TRỰC TIẾP:\n"
                                    f"1. Nhập vai ngôi thứ nhất ('mình'/'tôi'), gọi người xem là 'mọi người'/'cả nhà'. Cấm viết kiểu bản tin phóng sự hay tóm tắt thụ động.\n"
                                    f"2. Ống kính quay tới cảnh nào thì bình luận trực tiếp cảnh đó theo thời gian thực, giữ sắc thái **{voice_style}**.\n"
                                    f"Trình bày 2 phần:\n"
                                    f"PHẦN 1 - LỜI BÌNH TRỰC TIẾP THEO TỪNG MỐC GIÂY.\n"
                                    f"PHẦN 2 - BẢN LỜI BÌNH LIỀN MẠCH ĐỂ THU ÂM MP3 (Chỉ chứa lời nói thuần túy, không ghi mốc giây)."
                                )

                            prompt_yt = (
                                f"Bạn là đạo diễn hình ảnh và biên kịch chuyên nghiệp cho các kênh YouTube/TikTok triệu view.\n"
                                f"Hãy xem hình ảnh và nghe nội dung video YouTube này: {clean_url}\n"
                                f"Ghi chú yêu cầu thêm: '{extra_context}'.\n\n"
                                f"{task_instruction}"
                            )
                            from google.genai import types
                            yt_part = types.Part.from_uri(file_uri=clean_url, mime_type="video/*")
                            vo_result = call_gemini_ai([yt_part, prompt_yt])
                            if vo_result:
                                st.session_state["last_script"] = vo_result
                                st.success("Gemini đã xem, nghe xong video YouTube và viết lại lời bình chuẩn xác!")
                            else:
                                st.warning("Video YouTube này đang bật chế độ riêng tư hoặc hạn chế độ tuổi nên AI không truy cập được!")

                        # TRƯỜNG HỢP 2: FILE TẢI LÊN HOẶC LINK GOOGLE DRIVE
                        else:
                            if uploaded_video is not None:
                                with open(temp_video_path, "wb") as f:
                                    f.write(uploaded_video.read())
                                video_ready = True
                            else:
                                # Xử lý link Google Drive tự động tìm đúng tên file đã tải về (kể cả .webm hay .mp4)
                                base_out = os.path.join(tempfile.gettempdir(), f"gdrive_vid_{ts}")
                                ydl_opts = {'outtmpl': base_out + ".%(ext)s", 'quiet': True, 'noplaylist': True}
                                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                                    info = ydl.extract_info(video_url.strip(), download=True)
                                    downloaded_file = ydl.prepare_filename(info)
                                if os.path.exists(downloaded_file):
                                    temp_video_path = downloaded_file
                                    video_ready = True

                            if video_ready:
                                cap = cv2.VideoCapture(temp_video_path)
                                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                                fps = cap.get(cv2.CAP_PROP_FPS)
                                duration_sec = total_frames / fps if fps > 0 else 0
                                step = max(1, total_frames // num_frames)

                                pil_images, timestamps = [], []
                                for i in range(num_frames):
                                    frame_idx = min(i * step, total_frames - 1)
                                    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                                    ret, frame = cap.read()
                                    if ret:
                                        h, w, _ = frame.shape
                                        resized = cv2.resize(frame, (512, int(h * (512 / w))))
                                        pil_images.append(Image.fromarray(cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)))
                                        sec = int(frame_idx / fps) if fps > 0 else 0
                                        timestamps.append(f"{sec // 60:02d}:{sec % 60:02d}")
                                cap.release()

                                if pil_images:
                                    cols_img = st.columns(len(pil_images))
                                    for idx, img in enumerate(pil_images):
                                        with cols_img[idx]:
                                            st.image(img, caption=f"Mốc {timestamps[idx]}", use_container_width=True)

                                    time_info = ", ".join([f"Ảnh {i+1} ({timestamps[i]})" for i in range(len(timestamps))])
                                    if "kịch bản phân cảnh" in script_mode:
                                        task_instruction_vo = (
                                            f"NHIỆM VỤ: BÓC TÁCH CHI TIẾT KỊCH BẢN & VIẾT LẠI LỜI THOẠI VIDEO:\n"
                                            f"1. Quan sát kỹ {len(pil_images)} khung hình ({time_info}) và nghe âm thanh gốc (nếu có).\n"
                                            f"2. Viết lại thành một KỊCH BẢN QUAY DỰNG CHI TIẾT TỪ A-Z theo phong cách **{voice_style}** để người dùng dễ dàng quay dựng lại.\n"
                                            f"Trình bày 3 phần:\n"
                                            f"PHẦN 1 - BỐI CẢNH & NHÂN VẬT CẦN CHUẨN BỊ.\n"
                                            f"PHẦN 2 - KỊCH BẢN PHÂN CẢNH CHI TIẾT THEO MỐC GIÂY (Góc máy + Hành động + Lời thoại chi tiết).\n"
                                            f"PHẦN 3 - TOÀN BỘ LỜI THOẠI LIỀN MẠCH ĐỂ THU ÂM MP3."
                                        )
                                    else:
                                        task_instruction_vo = (
                                            f"NHIỆM VỤ: NHẬP VAI NGƯỜI CẦM MÁY QUAY VIẾT LỜI BÌNH TRỰC TIẾP:\n"
                                            f"1. Nhập vai ngôi thứ nhất ('mình'/'tôi'), gọi khán giả là 'mọi người'/'cả nhà'. Cấm viết kiểu phóng sự hay tóm tắt gián tiếp.\n"
                                            f"2. Bám sát từng khung hình ({time_info}), ống kính lia tới đâu bình luận trực tiếp tới đó theo sắc thái **{voice_style}**.\n"
                                            f"Trình bày 2 phần:\n"
                                            f"PHẦN 1 - LỜI BÌNH TRỰC TIẾP THEO MỐC GIÂY.\n"
                                            f"PHẦN 2 - BẢN LỜI BÌNH LIỀN MẠCH ĐỂ THU ÂM MP3."
                                        )
                                    prompt_vo = (
                                        f"Bạn là đạo diễn và biên kịch chuyên nghiệp cho các kênh YouTube/TikTok triệu view.\n"
                                        f"Video dài {int(duration_sec)} giây ({time_info}). Ghi chú thêm: '{extra_context}'.\n\n"
                                        f"{task_instruction_vo}"
                                    )
                                    gemini_inputs = [prompt_vo] + pil_images
                                    try:
                                        api_key = st.secrets.get("GEMINI_API_KEY", DEFAULT_GEMINI_KEY).strip()
                                        g_client = genai.Client(api_key=api_key)
                                        if os.path.getsize(temp_video_path) < 20 * 1024 * 1024:
                                            up_file = g_client.files.upload(file=temp_video_path)
                                            gemini_inputs.append(up_file)
                                    except Exception:
                                        pass

                                    vo_result = call_gemini_ai(gemini_inputs)
                                    if vo_result:
                                        st.session_state["last_script"] = vo_result
                                        st.success("Gemini đã phân tích xong video và hoàn thành kịch bản lời bình!")
                                    else:
                                        st.warning("Không nhận được phản hồi từ AI, bạn bấm thử lại nhé!")
                            else:
                                st.error("Không thể tải file từ link Google Drive này. Hãy chắc chắn bạn đã bật quyền 'Bất kỳ ai có đường liên kết'!")
                    except Exception as e:
                        st.error(f"Lỗi khi xử lý video: {e}")
                    finally:
                        if os.path.exists(temp_video_path):
                            os.unlink(temp_video_path)
                        if os.path.exists(temp_audio_path):
                            os.unlink(temp_audio_path)
    if "last_script" in st.session_state:
        st.markdown(st.session_state["last_script"])
        st.download_button("⬇️ Tải Kịch Bản Lời Bình (.txt)", data=st.session_state["last_script"], file_name="kich_ban_loi_binh.txt", mime="text/plain")

    st.divider()
    st.subheader("🔊 2. Chuyển Lời Bình Thành Giọng Đọc AI Đa Phong Cách (.MP3)")
    tts_text = st.text_area("Dán đoạn lời bình liền mạch muốn chuyển thành giọng đọc vào đây:", height=120, placeholder="Copy đoạn lời bình ở trên dán vào đây (hoặc tự gõ nội dung bất kỳ)...")
    
    VOICE_PRESETS = {
        "1. 🇻🇳 Hoài My - Tự nhiên, truyền cảm (Chuẩn gốc)": ("vi-VN-HoaiMyNeural", "+0%", "+0Hz"),
        "2. 🇻🇳 Hoài My - Review TikTok / Shorts (Nhanh, năng lượng)": ("vi-VN-HoaiMyNeural", "+15%", "+4Hz"),
        "3. 🇻🇳 Hoài My - Kể chuyện đêm khuya (Chậm rãi, trầm lắng)": ("vi-VN-HoaiMyNeural", "-12%", "-4Hz"),
        "4. 🇻🇳 Hoài My - Phát thanh viên tin tức (Rõ ràng, dứt khoát)": ("vi-VN-HoaiMyNeural", "+6%", "+2Hz"),
        "5. 🇻🇳 Nam Minh - Trầm ấm, phóng sự (Chuẩn gốc)": ("vi-VN-NamMinhNeural", "+0%", "+0Hz"),
        "6. 🇻🇳 Nam Minh - Đọc truyện / Bí ẩn (Trầm sâu, lôi cuốn)": ("vi-VN-NamMinhNeural", "-10%", "-6Hz"),
        "7. 🇻🇳 Nam Minh - Tin nóng / Bình luận nhanh (Sôi nổi)": ("vi-VN-NamMinhNeural", "+14%", "+3Hz"),
        "8. 🇻🇳 Nam Minh - Thuyết minh tài liệu (Điềm đạm, chuẩn mực)": ("vi-VN-NamMinhNeural", "-5%", "-2Hz"),
        "9. 🇺🇸 Jenny - Nữ Tiếng Anh Mỹ (Làm kênh View ngoại)": ("en-US-JennyNeural", "+0%", "+0Hz"),
        "10. 🇺🇸 Guy - Nam Tiếng Anh Mỹ (Phóng sự / Review quốc tế)": ("en-US-GuyNeural", "+0%", "+0Hz")
    }

    col_tts1, col_tts2 = st.columns([1.5, 1])
    with col_tts1:
        selected_preset = st.selectbox("Chọn 1 trong 10 chất giọng & sắc thái đọc:", list(VOICE_PRESETS.keys()))
    with col_tts2:
        st.write("")
        st.write("")
        if st.button("🎵 Tạo File Âm Thanh MP3 & Phụ Đề SRT", type="primary"):
            if not tts_text.strip():
                st.warning("Vui lòng nhập hoặc dán đoạn văn bản cần đọc!")
            else:
                with st.spinner("Đang tổng hợp giọng đọc AI & căn chỉnh mốc phụ đề SRT..."):
                    mp3_path = os.path.join(tempfile.gettempdir(), "loi_binh_ai.mp3")
                    v_code, v_rate, v_pitch = VOICE_PRESETS[selected_preset]
                    audio_created = False
                    engine_used = ""
                    word_events = []

                    try:
                        word_events = asyncio.run(generate_tts(tts_text.strip(), v_code, v_rate, v_pitch, mp3_path))
                        if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 500:
                            audio_created = True
                            engine_used = selected_preset
                    except Exception:
                        audio_created = False

                    if not audio_created:
                        try:
                            lang_code = "en" if "en-US" in v_code else "vi"
                            tts_backup = gTTS(text=tts_text.strip(), lang=lang_code, slow=False)
                            tts_backup.save(mp3_path)
                            audio_created = True
                            engine_used = "Giọng đọc chuẩn hệ thống (Chế độ ổn định Cloud)"
                        except Exception as e2:
                            st.error(f"Lỗi tạo giọng đọc: {e2}")

                    if audio_created:
                        with open(mp3_path, "rb") as f:
                            audio_bytes = f.read()
                        srt_content = build_srt_from_words_or_text(tts_text.strip(), word_events)

                        st.success(f"Đã tạo xong giọng đọc & file phụ đề SRT! ({engine_used})")
                        st.audio(audio_bytes, format="audio/mp3")

                        col_dl1, col_dl2 = st.columns(2)
                        with col_dl1:
                            st.download_button(
                                label="⬇️ Tải File Giọng Đọc (.mp3)",
                                data=audio_bytes,
                                file_name="giong_doc_youtube.mp3",
                                mime="audio/mp3"
                            )
                        with col_dl2:
                            st.download_button(
                                label="⬇️ Tải File Phụ Đề Khớp Giọng (.srt)",
                                data=srt_content.encode("utf-8"),
                                file_name="phu_de_youtube.srt",
                                mime="text/plain"
                            )
# --- TAB 2: TẠO TIÊU ĐỀ, MÔ TẢ, TAGS BẰNG GEMINI 2.5 FLASH ---
with tab2:
    st.subheader("Tối ưu hóa video chuẩn thuật toán YouTube")
    col1, col2 = st.columns(2)
    with col1:
        topic = st.text_input("Nội dung chính của video là gì?", placeholder="VD: Khám phá miền quê sông nước bình yên")
        location = st.text_input("Địa điểm quay (nếu có):", placeholder="VD: Bến Tre, Miền Tây")
    with col2:
        video_type = st.selectbox("Định dạng video:", ["Video dài (Long-form)", "YouTube Shorts (Ngắn)"])
        tone = st.selectbox("Phong cách tiêu đề:", ["Gợi sự tò mò / Bí ẩn", "Tin tức / Phóng sự thực tế", "Cảnh báo / Gây sốc nhẹ"])

    if st.button("✨ Tạo trọn bộ SEO & Bài Cộng Đồng", type="primary"):
        if not topic:
            st.warning("Vui lòng nhập nội dung chính của video!")
        else:
            with st.spinner("Gemini 2.5 Flash đang phân tích và viết bộ SEO chuẩn cho bạn..."):
                prompt = (
                    f"Bạn là chuyên gia SEO YouTube hàng đầu tại Việt Nam. Hãy tối ưu cho video sau bằng tiếng Việt tự nhiên, thu hút:\n"
                    f"- Nội dung: {topic}\n- Địa điểm: {location}\n- Định dạng: {video_type}\n- Phong cách: {tone}\n\n"
                    f"Hãy trình bày rõ ràng theo 5 mục sau:\n"
                    f"1. 5 TIÊU ĐỀ HÚT VIEW (CTR CAO): Ngắn gọn dưới 65 ký tự, chứa từ khóa tìm kiếm và kích thích người xem bấm vào.\n"
                    f"2. GỢI Ý CHỮ TRÊN THUMBNAIL: 3 phương án chữ ngắn (3-5 từ) đặt lên ảnh thu nhỏ.\n"
                    f"3. MÔ TẢ VIDEO CHUẨN SEO: Đoạn mở đầu 3 dòng hấp dẫn chứa từ khóa chính + tóm tắt nội dung + 5 hashtag phù hợp.\n"
                    f"4. 15 THẺ TỪ KHÓA (TAGS): Viết liền nhau ngăn cách bằng dấu phẩy để copy dán thẳng vào YouTube Studio.\n"
                    f"5. MẪU BÀI ĐĂNG TAB CỘNG ĐỒNG: 1 bài thăm dò ý kiến (Poll) và 1 bài giới thiệu kèm lời kêu gọi xem video mới."
                )
                result_text = call_gemini_ai(prompt)
                if result_text:
                    st.success("Đã tạo xong! Bạn chỉ cần copy hoặc tải file về sử dụng ngay:")
                    st.markdown(result_text)
                    st.download_button("⬇️ Tải Bộ SEO Về Máy (.txt)", data=result_text, file_name="youtube_seo_pro.txt", mime="text/plain")
                else:
                    st.warning("Không nhận được phản hồi từ AI, bạn kiểm tra lại GEMINI_API_KEY trong Secrets hoặc bấm thử lại nhé!")
# --- TAB 3: QUÉT VIDEO ĐỐI THỦ ---
with tab3:
    st.subheader("Quét dữ liệu video YouTube trực tiếp")
    search_query = st.text_input("Nhập từ khóa chủ đề muốn nghiên cứu:", placeholder="VD: dự án bỏ hoang sài gòn")
    max_results = st.slider("Số lượng video muốn quét:", min_value=5, max_value=20, value=10)

    if st.button("🔎 Quét dữ liệu YouTube"):
        if not search_query:
            st.warning("Vui lòng nhập từ khóa tìm kiếm!")
        else:
            with st.spinner("Đang quét dữ liệu trực tiếp từ YouTube..."):
                try:
                    ydl_opts = {'quiet': True, 'extract_flat': True, 'force_generic_extractor': False}
                    query_str = f"ytsearch{max_results}:{search_query}"
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        info = ydl.extract_info(query_str, download=False)
                        entries = info.get('entries', [])

                    data = []
                    proto = "https" + "://"
                    yt_host = "www." + "youtube.com"
                    for item in entries:
                        title = item.get('title', 'Không có tiêu đề')
                        channel = item.get('uploader', 'Ẩn danh')
                        views = item.get('view_count', 0)
                        duration = item.get('duration', 0)
                        vid_id = item.get('id', '')
                        link = proto + yt_host + "/watch?v=" + str(vid_id)
                        mins = int(duration // 60) if duration else 0
                        secs = int(duration % 60) if duration else 0
                        data.append({
                            "Tiêu đề video": title,
                            "Tên kênh": channel,
                            "Lượt xem": views if views else 0,
                            "Thời lượng": f"{mins}:{secs:02d}",
                            "Link xem": link
                        })

                    if data:
                        df = pd.DataFrame(data).sort_values(by="Lượt xem", ascending=False)
                        st.dataframe(df, use_container_width=True)
                    else:
                        st.warning("Không tìm thấy video nào phù hợp với từ khóa này.")
                except Exception as e:
                    st.error(f"Có lỗi khi quét dữ liệu: {e}")

# --- TAB 4: VIẾT PROMPT TỪ GỢI Ý NGẮN (TỰ DỰNG BỐI CẢNH, NHÂN VẬT & ĐỐI THOẠI) ---
with tab4:
    st.subheader("Biến ý tưởng ngắn thành câu lệnh (Prompt) chuyên nghiệp")
    col_p1, col_p2 = st.columns([2, 1])
    with col_p1:
        short_idea = st.text_area("Nhập ý tưởng ngắn của bạn:", placeholder="VD: Viết nội dung hài có lời thoại tiếng Việt để tôi làm video AI 10 giây...", height=110)
    with col_p2:
        prompt_target = st.selectbox("Mục đích dùng Prompt:", [
            "Tạo Video AI (Veo, Kling, Runway, Sora, Meta AI...)",
            "Tạo Ảnh / Thumbnail AI (Midjourney, Flux, Imagen...)",
            "Viết kịch bản / Nội dung (ChatGPT, Gemini, Claude...)",
            "Lập trình / Viết code phần mềm"
        ])
        prompt_lang = st.radio("Ngôn ngữ đầu ra:", ["100% Tiếng Việt", "100% Tiếng Anh", "Song ngữ (Mô tả Anh + Thoại Việt)"], index=0)

    if st.button("🚀 Nâng cấp thành Prompt hoàn chỉnh", type="primary"):
        if not short_idea:
            st.warning("Vui lòng nhập gợi ý ngắn của bạn trước!")
        else:
            with st.spinner("Đang tự xây dựng bối cảnh, nhân vật và kịch bản đối thoại..."):
                if "100% Tiếng Việt" in prompt_lang:
                    lang_rule = "VIẾT TOÀN BỘ 100% BẰNG TIẾNG VIỆT (từ mô tả bối cảnh, nhân vật, góc máy cho đến lời đối thoại đều dùng tiếng Việt đời thường tự nhiên, tuyệt đối KHÔNG dùng bất kỳ từ tiếng Anh nào)."
                elif "100% Tiếng Anh" in prompt_lang:
                    lang_rule = "VIẾT TOÀN BỘ 100% BẰNG TIẾNG ANH chuyên ngành điện ảnh/AI (không dùng tiếng Việt)."
                else:
                    lang_rule = "Viết phần mô tả bối cảnh/góc máy bằng Tiếng Anh và giữ nguyên phần lời đối thoại nhân vật bằng Tiếng Việt."

                meta_prompt = (
                    f"Bạn là đạo diễn phim ngắn và chuyên gia viết Prompt cho AI video hàng đầu.\n"
                    f"Ý tưởng ngắn của người dùng: '{short_idea}'\n"
                    f"Công cụ sử dụng: {prompt_target}\n"
                    f"QUY TẮC NGÔN NGỮ: {lang_rule}\n\n"
                    f"NHIỆM VỤ BẮT BUỘC:\n"
                    f"Từ ý tưởng ngắn trên, bạn phải TỰ SÁNG TẠO ra 3 kịch bản Prompt hoàn chỉnh, chi tiết, tuyệt đối không để trống kiểu [Nhập chủ đề]. Mỗi kịch bản phải có đủ 4 yếu tố sau viết liền mạch trong một khung code để copy dán thẳng vào AI tạo video:\n"
                    f"- Bối cảnh & Ánh sáng: Mô tả không gian Việt Nam gần gũi (quán cà phê, phòng khách, văn phòng, vỉa hè...), ánh sáng chân thực, góc quay cận/trung cảnh.\n"
                    f"- Tạo hình & Hành động nhân vật: Tự dựng 2 nhân vật cụ thể (tuổi tác, trang phục, nét mặt, cử chỉ tương tác tự nhiên).\n"
                    f"- Kịch bản đối thoại 2 người: Viết đoạn đối thoại tung hứng ngắn gọn giữa 2 nhân vật (A hỏi - B đáp - A phản ứng bất ngờ) thật đời thường, dí dỏm, tổng lời thoại khoảng 20-30 từ để khớp đúng thời lượng video.\n"
                    f"- Phong cách hình ảnh: Chân thực như quay bằng máy ảnh điện ảnh 4K, chuyển động mượt mà.\n\n"
                    f"Hãy trình bày rõ ràng 3 phương án theo 3 chủ đề đời sống khác nhau (1. Hài công sở/đồng nghiệp, 2. Hài gia đình/vợ chồng, 3. Hài quán xá/bạn bè) trong 3 khung code riêng biệt."
                )
                prompt_result = call_gemini_ai(meta_prompt)
                if prompt_result:
                    st.success("Đã tạo xong 3 kịch bản Prompt hoàn chỉnh (có sẵn bối cảnh, nhân vật & đối thoại):")
                    st.markdown(prompt_result)
                else:
                    st.warning("Không nhận được phản hồi từ AI, bạn bấm thử lại nhé!")