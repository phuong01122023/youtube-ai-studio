import streamlit as st
import yt_dlp
import pandas as pd
import cv2
import base64
import tempfile
import os
import asyncio
import edge_tts
import requests
import urllib.parse
import datetime
from g4f.client import Client

st.set_page_config(page_title="YouTube AI Studio Pro - Thương Mại", page_icon="🚀", layout="wide")

# ==============================================================================
# CẤU HÌNH KHÓA BẢN QUYỀN (ĐÃ ĐIỀN SẴN LINK SHEETS & ZALO CỦA BẠN)
# ==============================================================================
SHEET_URL = "https://docs.google.com/spreadsheets/d/10EHYwekM0ZiCqa7v3PBjxl6xGxE0N7-bfhPzyjNx9_c/edit?usp=sharing"
ZALO_CONTACT = "Liên hệ Zalo: 0867001015 (Gói 30 ngày: 199k | Vĩnh viễn: 599k)"

def check_license_from_sheet(input_key):
    clean_key = input_key.strip()
    if clean_key == "VIP-ADMIN":
        return True, "Gói Chủ Sở Hữu (Quyền Quản Trị)"
    try:
        sheet_id = SHEET_URL.split("/d/")[1].split("/")[0]
        proto = "https" + "://"
        host = "docs." + "google.com"
        csv_url = proto + host + "/spreadsheets/d/" + sheet_id + "/export?format=csv"
        df_keys = pd.read_csv(csv_url)
        
        match = df_keys[df_keys['Key'].astype(str).str.strip() == clean_key]
        if not match.empty:
            plan_name = str(match.iloc[0]['Goi_Dich_Vu']).strip()
            exp_str = str(match.iloc[0]['Ngay_Het_Han']).strip()
            exp_date = datetime.datetime.strptime(exp_str, "%Y-%m-%d").date()
            today = datetime.date.today()
            
            if today <= exp_date:
                days_left = (exp_date - today).days
                return True, f"{plan_name} (Còn {days_left} ngày)"
            else:
                return False, f"Mã đã hết hạn từ ngày {exp_str}!"
        return False, "Mã kích hoạt không tồn tại trên hệ thống!"
    except Exception:
        return False, "Không thể kiểm tra mã (Kiểm tra lại mạng hoặc định dạng ngày trên Sheet)!"

with st.sidebar:
    st.header("🔐 Kích Hoạt Bản Quyền")
    user_key = st.text_input("Nhập Mã Kích Hoạt (License Key):", value="", type="password", placeholder="Nhập mã của bạn...")
    
    if user_key:
        is_activated, status_msg = check_license_from_sheet(user_key)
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

# ==============================================================================
# GIAO DIỆN CHÍNH SAU KHI ĐÃ KÍCH HOẠT MÃ KHÓA THÀNH CÔNG
# ==============================================================================
st.title("🚀 YouTube AI Studio Pro: Trọn Gói Sáng Tạo & SEO")
st.markdown("Quy trình khép kín: **Tối ưu SEO ➔ Tạo ảnh Thumbnail ➔ Soi đối thủ ➔ Viết Prompt ➔ Xem video viết lời bình & Xuất MP3**.")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "✍️ 1. Tạo Tiêu Đề & SEO",
    "🎨 2. Tạo Ảnh Thumbnail AI",
    "🔍 3. Quét Video Đối Thủ",
    "💡 4. Viết Prompt Chuyên Sâu",
    "🎬 5. Xem Video & Xuất MP3"
])

def call_free_ai(prompt_text):
    client = Client()
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt_text}],
    )
    return response.choices[0].message.content

async def generate_tts(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

# --- TAB 1: TẠO TIÊU ĐỀ, MÔ TẢ, TAGS ---
with tab1:
    st.subheader("Tối ưu hóa video chuẩn thuật toán YouTube")
    col1, col2 = st.columns(2)
    with col1:
        topic = st.text_input("Nội dung chính của video là gì?", placeholder="VD: Tình trạng tòa nhà dừng thi công nhiều năm tại TP.HCM")
        location = st.text_input("Địa điểm quay (nếu có):", placeholder="VD: Quận 1, TP.HCM")
    with col2:
        video_type = st.selectbox("Định dạng video:", ["Video dài (Long-form)", "YouTube Shorts (Ngắn)"])
        tone = st.selectbox("Phong cách tiêu đề:", ["Gợi sự tò mò / Bí ẩn", "Tin tức / Phóng sự thực tế", "Cảnh báo / Gây sốc nhẹ"])

    if st.button("✨ Tạo trọn bộ SEO & Bài Cộng Đồng", type="primary"):
        if not topic:
            st.warning("Vui lòng nhập nội dung chính của video!")
        else:
            with st.spinner("AI đang phân tích và viết bộ SEO chuẩn cho bạn..."):
                try:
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
                    result_text = call_free_ai(prompt)
                    if result_text and len(result_text.strip()) > 20:
                        st.success("Đã tạo xong! Bạn chỉ cần copy sử dụng ngay:")
                        st.markdown(result_text)
                    else:
                        st.warning("Hệ thống đang xử lý chậm, bạn bấm nút tạo lại thêm 1 lần nữa nhé!")
                except Exception as e:
                    st.error(f"Đang chuyển đổi máy chủ AI, bạn bấm tạo lại lần nữa nhé! (Chi tiết: {e})")
# --- TAB 2: TẠO ẢNH THUMBNAIL AI ---
with tab2:
    st.subheader("Tạo ảnh thu nhỏ (Thumbnail) chuẩn tỷ lệ 16:9 bằng AI")
    col_t1, col_t2 = st.columns([2, 1])
    with col_t1:
        thumb_idea = st.text_input("Mô tả ý tưởng ảnh bìa bạn muốn vẽ:", placeholder="VD: Tòa nhà chọc trời đang xây dở bị bỏ hoang đầy rêu phong lúc hoàng hôn, kịch tính")
    with col_t2:
        thumb_style = st.selectbox("Phong cách ảnh bìa:", [
            "Ảnh chụp thực tế điện ảnh (Photorealistic, 8k, dramatic lighting)",
            "Tin tức thời sự nổi bật (High contrast, news documentary style)",
            "Minh họa 3D sống động (3D render, vibrant colors, Unreal Engine 5)"
        ])
        aspect_ratio = st.radio("Kích thước ảnh:", ["YouTube Ngang (1280x720)", "Shorts / TikTok Dọc (720x1280)"], horizontal=True)

    if st.button("🎨 Vẽ Ảnh Thumbnail Ngay", type="primary"):
        if not thumb_idea:
            st.warning("Vui lòng nhập ý tưởng ảnh bìa trước!")
        else:
            with st.spinner("AI đang thiết kế ảnh bìa độ nét cao (mất khoảng 10-15 giây)..."):
                try:
                    en_prompt = call_free_ai(f"Translate and expand this YouTube thumbnail idea into a vivid, high-CTR English image prompt (under 40 words, no text on image): '{thumb_idea}'. Style: {thumb_style}")
                    encoded_p = urllib.parse.quote(en_prompt.strip())
                    
                    w_img, h_img = (1280, 720) if "Ngang" in aspect_ratio else (720, 1280)
                    proto = "https" + "://"
                    img_host = "image." + "pollinations.ai"
                    img_url = proto + img_host + "/prompt/" + encoded_p + f"?width={w_img}&height={h_img}&nologo=true&seed=99"
                    
                    img_resp = requests.get(img_url, timeout=45)
                    if img_resp.status_code == 200:
                        st.success("Đã vẽ xong ảnh Thumbnail! Bạn có thể bấm nút bên dưới để tải về:")
                        st.image(img_resp.content, caption=f"Prompt AI đã dùng: {en_prompt}", use_container_width=True)
                        st.download_button(
                            label="⬇️ Tải Ảnh Thumbnail Về Máy (.jpg)",
                            data=img_resp.content,
                            file_name="youtube_thumbnail_ai.jpg",
                            mime="image/jpeg"
                        )
                    else:
                        st.warning("Máy chủ vẽ ảnh đang bận, bạn bấm nút vẽ lại sau vài giây nhé!")
                except Exception as e:
                    st.error(f"Lỗi khi tạo ảnh: {e}")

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

# --- TAB 4: VIẾT PROMPT TỪ GỢI Ý NGẮN ---
with tab4:
    st.subheader("Biến ý tưởng ngắn thành câu lệnh (Prompt) chuyên nghiệp")
    col_p1, col_p2 = st.columns([2, 1])
    with col_p1:
        short_idea = st.text_area("Nhập ý tưởng ngắn của bạn:", placeholder="VD: Cảnh flycam quay một tòa nhà cao tầng bị bỏ hoang...", height=110)
    with col_p2:
        prompt_target = st.selectbox("Mục đích dùng Prompt:", [
            "Tạo Video AI (Meta AI, Runway, Kling, Sora...)",
            "Tạo Ảnh / Thumbnail AI (Midjourney, Flux, Imagen...)",
            "Viết kịch bản / Nội dung (ChatGPT, Gemini, Claude...)",
            "Lập trình / Viết code phần mềm"
        ])
        prompt_lang = st.radio("Ngôn ngữ đầu ra:", ["Tiếng Anh (Chuẩn nhất)", "Tiếng Việt", "Song ngữ"], index=0)

    if st.button("🚀 Nâng cấp thành Prompt hoàn chỉnh", type="primary"):
        if not short_idea:
            st.warning("Vui lòng nhập gợi ý ngắn của bạn trước!")
        else:
            with st.spinner("Đang tối ưu hóa cấu trúc câu lệnh..."):
                try:
                    meta_prompt = (
                        f"Bạn là chuyên gia Prompt Engineer. Từ gợi ý ngắn: '{short_idea}', "
                        f"hãy viết 3 phiên bản Prompt sắc nét nhất cho mục đích: {prompt_target}. Ngôn ngữ: {prompt_lang}. "
                        f"Trình bày 3 bản (Tiêu chuẩn, Chi tiết cao, Sáng tạo) trong khung code riêng biệt để dễ Copy."
                    )
                    prompt_result = call_free_ai(meta_prompt)
                    if prompt_result and len(prompt_result.strip()) > 20:
                        st.success("Đã tạo xong 3 mẫu Prompt chuyên sâu:")
                        st.markdown(prompt_result)
                    else:
                        st.warning("Hệ thống đang xử lý chậm, bạn bấm tạo lại lần nữa nhé!")
                except Exception as e:
                    st.error(f"Có lỗi xảy ra: {e}")
# --- TAB 5: XEM VIDEO, VIẾT LỜI BÌNH & XUẤT GIỌNG ĐỌC MP3 ---
with tab5:
    st.subheader("Xem diễn biến video, viết lời bình & Xuất file giọng đọc MP3")
    uploaded_video = st.file_uploader("1. Chọn file video từ máy tính (MP4, MOV, AVI):", type=["mp4", "mov", "avi", "mkv"])

    if uploaded_video is not None:
        col_v1, col_v2 = st.columns([1.2, 1])
        with col_v1:
            st.video(uploaded_video)
        with col_v2:
            voice_style = st.selectbox("Phong cách kịch bản lời bình:", [
                "Phóng sự thực tế / Tin tức chuyên nghiệp",
                "Kể chuyện cuốn hút / Gợi sự tò mò",
                "Đời thường, mộc mạc, gần gũi",
                "Hài hước, dí dỏm, bắt trend"
            ])
            num_frames = st.slider("Số mốc cảnh AI phân tích:", min_value=4, max_value=12, value=6)
            extra_context = st.text_input("Ghi chú bối cảnh thêm (nếu có):", placeholder="VD: Quay tại dự án X bị dừng 10 năm...")

            if st.button("🎙️ Xem Video & Viết Kịch Bản", type="primary"):
                with st.spinner("Đang trích xuất phân cảnh và phân tích video..."):
                    tfile = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
                    tfile.write(uploaded_video.read())
                    tfile.close()

                    try:
                        cap = cv2.VideoCapture(tfile.name)
                        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                        fps = cap.get(cv2.CAP_PROP_FPS)
                        duration_sec = total_frames / fps if fps > 0 else 0
                        step = max(1, total_frames // num_frames)

                        frames_base64, timestamps, preview_images = [], [], []
                        for i in range(num_frames):
                            frame_idx = min(i * step, total_frames - 1)
                            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                            ret, frame = cap.read()
                            if ret:
                                h, w, _ = frame.shape
                                resized = cv2.resize(frame, (512, int(h * (512 / w))))
                                preview_images.append(cv2.cvtColor(resized, cv2.COLOR_BGR2RGB))
                                _, buffer = cv2.imencode('.jpg', resized, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
                                frames_base64.append(base64.b64encode(buffer).decode('utf-8'))
                                sec = int(frame_idx / fps) if fps > 0 else 0
                                timestamps.append(f"{sec // 60:02d}:{sec % 60:02d}")

                        cap.release()
                        os.unlink(tfile.name)

                        if frames_base64:
                            cols_img = st.columns(len(preview_images))
                            for idx, img in enumerate(preview_images):
                                with cols_img[idx]:
                                    st.image(img, caption=f"Mốc {timestamps[idx]}", use_container_width=True)

                            time_info = ", ".join([f"Ảnh {i+1} ({timestamps[i]})" for i in range(len(timestamps))])
                            prompt_vo = (
                                f"Đây là {len(frames_base64)} khung hình theo trình tự thời gian của video dài {int(duration_sec)} giây ({time_info}). "
                                f"Bối cảnh: '{extra_context}'. Hãy viết kịch bản LỜI BÌNH tiếng Việt tự nhiên theo phong cách: **{voice_style}**.\n"
                                f"Trình bày 2 phần rõ ràng:\n"
                                f"PHẦN A - KỊCH BẢN CHI TIẾT THEO MỐC GIÂY\n"
                                f"PHẦN B - ĐOẠN VĂN ĐỌC LIỀN MẠCH (Chỉ chứa lời thoại thuần túy để đưa vào máy đọc, không ghi chú thích thời gian)."
                            )

                            content_list = [{"type": "text", "text": prompt_vo}]
                            for b64 in frames_base64:
                                content_list.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})

                            client = Client()
                            response = client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": content_list}])
                            vo_result = response.choices[0].message.content

                            if vo_result and len(vo_result.strip()) > 20:
                                st.session_state["last_script"] = vo_result
                                st.success("Đã viết xong kịch bản lời bình!")
                            else:
                                st.warning("Máy chủ Vision AI đang bận, bạn bấm nút viết lại sau vài giây nhé!")
                    except Exception as e:
                        if os.path.exists(tfile.name):
                            os.unlink(tfile.name)
                        st.error(f"Lỗi đọc video: {e}")

    if "last_script" in st.session_state:
        st.markdown(st.session_state["last_script"])

    st.divider()
    st.subheader("🔊 2. Chuyển Lời Bình Thành Giọng Đọc AI (.MP3)")
    tts_text = st.text_area("Dán đoạn lời bình liền mạch muốn chuyển thành giọng đọc vào đây:", height=120, placeholder="Copy đoạn lời bình ở trên dán vào đây (hoặc tự gõ nội dung bất kỳ)...")
    col_tts1, col_tts2 = st.columns(2)
    with col_tts1:
        voice_choice = st.selectbox("Chọn giọng đọc tiếng Việt:", [
            "vi-VN-HoaiMyNeural (Nữ miền Nam - Truyền cảm, tự nhiên)",
            "vi-VN-NamMinhNeural (Nam miền Bắc - Trầm ấm, phóng sự)"
        ])
    with col_tts2:
        st.write("")
        st.write("")
        if st.button("🎵 Tạo File Âm Thanh MP3", type="primary"):
            if not tts_text.strip():
                st.warning("Vui lòng nhập hoặc dán đoạn văn bản cần đọc!")
            else:
                with st.spinner("Đang tổng hợp giọng đọc AI..."):
                    try:
                        voice_code = voice_choice.split(" ")[0]
                        mp3_path = os.path.join(tempfile.gettempdir(), "loi_binh_ai.mp3")
                        asyncio.run(generate_tts(tts_text.strip(), voice_code, mp3_path))
                        
                        with open(mp3_path, "rb") as f:
                            audio_bytes = f.read()
                        
                        st.success("Đã tạo xong file giọng đọc!")
                        st.audio(audio_bytes, format="audio/mp3")
                        st.download_button(
                            label="⬇️ Tải File Giọng Đọc Về Máy (.mp3)",
                            data=audio_bytes,
                            file_name="giong_doc_youtube_ai.mp3",
                            mime="audio/mp3"
                        )
                    except Exception as e:
                        st.error(f"Lỗi tạo giọng đọc: {e}")