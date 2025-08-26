import streamlit as st

print("page reload")

st.set_page_config(
    page_title = "이탈리안롯 도감",
    page_icon = "./images/Bombardiro_Crocodilo.webp"
)

st.markdown("""
<style>
img{
    max-height: 300px;
}
.st-emotion-cache-yty0fn.etg4nir4 div {
    display:flex;
    justify-content: center;
    font-size: 13px;
}

# [data-testid="stIconMaterial"] {
#     visibility: hidden;
    
[data-testid="stMarkdownContainer"] p {
    pointer-events: none;
}
</style>            
""", unsafe_allow_html=True)

st.title("Italian Brainrot 도감")
# subheader은 소제목 느낌
st.markdown("**이탈리안롯**을 하나씩 추가해서 도감을 채워보세요!")


type_emoji_dict = {
    "상어" : "🦈",
    "나이키" : "✓",
    "악어" : "🐊",
    "폭격기" : "🛩️",
    "야구방망이" : "🏏",
    "통나무" : "🟫",
    "코끼리" : "🐘",
    "선인장" : "🌵",
    "샌들" : "👡",
    "발레리나" : "🩰",
    "카푸치노" : "☕️",
    "원숭이" : "🐵",
    "나무" : "🌳",
    "발" : "🦶",
    "침팬지" : "🦧",
    "바나나" : "🍌",
    "거위" : "🦢",
    "새우" : "🦐",
    "고양이" : "🐈"
}

example_italianrot = {
    "name" : "트리피 트로피",
    "motives" : ["새우","고양이"],
    "image_url" : "https://i.namu.wiki/i/KV1tD3UNasaI2w9GByXzLvJBg1AuMzSZUfu2GYpb6oAcNQ3f9a6buMJWTPyKBmRm-Ye-QZk5eXVKlpgoTQ42JA6pG6oyC7ajzKo8JHCIGMq3YorF8vG9UWcviCwQPHO7658gqVoCekb2iQUPA8PVGQ.webp"
}


initial_italianrots = [
    {
        "name" : "트랄랄레로 트랄랄라",
        "motives" : ["상어", "나이키"],
        "image_url" : "https://i.namu.wiki/i/kp_aPBHzIAtHG0QgOjdJK4jbExUA4p90d4r8LFIWpiUAAEJmwPBXjXx5Tt33hjLa9ocSREC18KnDNy8VIpk03FGmlN8aoFL868xxGp0yiCzYtt9jSjFQABNMJt2e7U6xV1NbUzmAPOdSX4JjNwdCUQ.webp"
    },
    {
        "name" : "봄바르디로 크로코딜로",
        "motives" : ["폭격기", "악어"],
        "image_url" : "https://i.namu.wiki/i/LBzBDqyhlXfdpDwg2SxhgUMG-ALEkJXI2ZVU_FmzAjsV46o0YNQuyyp2KKWAivsfOeWNvCHyNoG0fCXVGKrlo3M9vyJR5Lhpg5D-1okWEUknWxtyM5RSErGbCekHnGn4Kn6I8GxCRmjMQiPLOTZCKA.webp"
    },
    {
        "name" : "퉁 퉁 퉁 퉁 퉁 퉁 퉁 퉁 퉁 사후르",
        "motives" : ["야구방망이", "통나무"],
        "image_url" : "https://i.namu.wiki/i/J6Hu0Sd0SxUOB38idE_0HFDb4gGjFOUiWr73CF2SskRAUHn49irgaxNDnM3FNhvR_7le4eF-_bmVj9tupfaEauaoR8SMR-Jr8dCYGUuZSHhITbFxClOr0FOle3w4N8IKFg5wUp3eZ3dz23FtF27NwA.webp"
    },
    {
        "name" : "리릴리 라릴라",
        "motives" : ["코끼리", "선인장", "샌들"],
        "image_url" : "https://i.namu.wiki/i/m-Rr7aWz8wMjVq1ONJ2tQLQLHxqiAT3IE1eJVy7QhmLnuxxT8tnq7QQvmTyrl2IFHBK6SUpJP2xZb_W1gIrbZaFP5LUDY0WbzHjzLK5a-fXajoCGegiAjl2sAmCCT5NKWml-NoMlawJ1DHnenjU1OQ.webp"
    },
    {
        "name" : "브르르 브르르 파타핌",
        "motives" : ["원숭이", "나무", "발"],
        "image_url" : "https://i.namu.wiki/i/fp5zWS0XhsMf_zYrzgsU57TgrhXXlF9xgtWNl9ntvY7CJJY3-_NzLTXUWlN_DVaTWmdNVccZmPDfFUXbfB_J3XbG0xrDtrL9E8-8LtqOarexfSRPiQd1U8NgyyLreH3xz1wgPXeoS-kjPP6eF7KAgA.webp"
    },
    {
        "name" : "발레리나 카푸치나",
        "motives" : ["발레리나", "카푸치노"],
        "image_url" : "https://i.namu.wiki/i/O4lEs5jqBCvoNPSAyE21wTVFsO5MQ04dC5Xzw4M41e_6Pxlnx-j30A7ieLvAB9rIGv_XtvtkG2ucmMHqnds4WOUKzkIlDm4_bzGJzs2LzgNPyU7qiLGWKFCKqBQRlxKoJuZs2YKHi9glbLASwlCoBA.webp"
    } 
]

if "italianrots" not in st.session_state:  # session_state는 화면이 꺼지거나, 새로고침 할 시 사라짐
    st.session_state.italianrots = initial_italianrots
    
auto_complete = st.toggle("예시 데이터로 채우기")
# print("page_reload, auto_complete", auto_complete)

with st.form(key = "form"):
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input(
            label = "이탈리안롯 이름",
            value = example_italianrot["name"] if auto_complete else ""
        )
    with col2:
        types = st.multiselect(
            label = "이탈리안롯 속성",
            options=list(type_emoji_dict.keys()),
            max_selections=3,
            default = example_italianrot["motives"] if auto_complete else []
        )
    image_url = st.text_input(
        label = "이탈리안롯 이미지 URL",
        value = example_italianrot["image_url"] if auto_complete else ""
    )
    submit = st.form_submit_button(label="Submit")
    
    if submit:
        # 예외처리 (값이 빠졌을 때)
        if not name:
            st.error("이탈리안롯의 이름을 입력해주세요.")
        elif len(types) == 0:
            st.error("이탈리안롯의 특성을 적어도 한 개 이상 선택해주세요.")
        else:
            st.success("이탈리안롯을 추가할 수 있습니다.")
            st.session_state.italianrots.append({
                "name" : name,
                "motives" : types,
                "image_url" : image_url if image_url else "./images/default.webp"
            })


for i in range(0, len(st.session_state.italianrots), 3):
    row_italianrot = st.session_state.italianrots[i:i+3]
    cols = st.columns(3)
    for j in range(len(row_italianrot)):
        with cols[j]:
            italianrot = row_italianrot[j]
            with st.expander(label = f"**{i+j+1} - {italianrot['name']}**", expanded=True):
                st.image(italianrot["image_url"], width=250)
                emoji_types = [f"{type_emoji_dict[x]} {x}" for x in italianrot["motives"]]
                st.text(" / ".join(emoji_types))
                
                delete_button = st.button(label="삭제", key=i+j, use_container_width=True)
                if delete_button:
                    print("delete button clicked")
                    del st.session_state.italianrots[i+j]
                    st.rerun()

