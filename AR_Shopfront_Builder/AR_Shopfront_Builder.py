import json, uuid, os
from datetime import datetime
import streamlit as st

REG_PATH = "shopfront_registry.json"
IMG_DIR = "shopfront_images"
os.makedirs(IMG_DIR, exist_ok=True)

def load_registry():
    if not os.path.exists(REG_PATH):
        return []
    with open(REG_PATH, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_registry(data):
    with open(REG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def new_id(prefix):
    return f"{prefix}-{str(uuid.uuid4())[:8].upper()}"

OVERMORROW_PACKS = {
    "Whitehall-Civic Classic": {
        "materials": ["whitewashed plaster", "ashlar stone base", "painted timber", "brass railings"],
        "features": ["arched windows", "pedimented door", "fanlight", "mullioned glazing"],
        "ornament":  ["acanthus scrolls", "dentil cornice", "egg-and-dart"],
        "signage":   "hand-painted gilt lettering on black enamel board",
        "age_wear":  "subtle soot, brass polish stains"
    }
}

STELO_PACKS = {
    "Ravenshead Apothecary": {
        "materials": ["slate stone", "charred timber braces", "forged iron straps"],
        "features": ["deep eaves", "double-board door", "narrow leaded windows"],
        "ornament":  ["carved raven emblem", "faint etched glyphs"],
        "signage":   "dyed canvas awning with hand-brushed emblem",
        "age_wear":  "rain-darkened wood, moss in joints"
    }
}

NEG_OVERMORROW = "cartoon, CGI, 3D render, low-poly, plastic, over-smooth, blurry, oversaturated, watermark, text artifacts, distorted perspective"
NEG_STELO = "cartoonish, fantasy glow, floating props, neon color, game HUD, watermark, exaggerated proportions, uncanny geometry"

def assemble_prompt(world, district, shop_type, style_dict, time_of_day, weather, season,
                    focal_mm, shot, extra_notes):
    base_photo = "ultra-photo, 50mm lens, natural light, shallow DOF, realistic shadows, crisp textures"
    if world == "Stelo Vienas":
        base_photo = "ultra-photo, 50mm lens, naturalistic light, soft atmospheric haze, true-to-material textures"

    mat = ", ".join(style_dict["materials"])
    feat = ", ".join(style_dict["features"])
    orn = ", ".join(style_dict["ornament"])
    sign = style_dict["signage"]
    wear = style_dict["age_wear"]
    district_bit = f" in {district}" if district else ""
    notes = f"; {extra_notes.strip()}" if extra_notes else ""
    prompt = (f"Street-level photo of a {shop_type} shopfront{district_bit}; "
              f"facade materials: {mat}; features: {feat}; ornament: {orn}; signage: {sign}; age/wear: {wear}; "
              f"setting: {weather}, {season}, time of day: {time_of_day}; camera: {focal_mm}mm, {shot}; "
              f"{base_photo}{notes}.")
    negative = NEG_OVERMORROW if world == "Overmorrow" else NEG_STELO
    return prompt, negative

def pack_options(world):
    return OVERMORROW_PACKS if world == "Overmorrow" else STELO_PACKS

st.set_page_config(page_title="A.R. Photo-Real Shopfront Builder", layout="wide")
st.title("A.R. Photo-Real Shopfront Builder")
st.caption("Generate photoreal prompts and log shopfronts to the Buildings Register.")

tabs = st.tabs(["🧪 Builder", "📚 Registry"])

with tabs[0]:
    world = st.radio("World", ["Overmorrow", "Stelo Vienas"], horizontal=True)
    style_pack_name = st.selectbox("Style Pack", list(pack_options(world).keys()))
    style_pack = pack_options(world)[style_pack_name]
    district = st.text_input("District / Area", placeholder="e.g., Leeks Hill")
    building_name = st.text_input("Building Name")
    shop_type = st.text_input("Shop / Trade Type")
    time_of_day = st.selectbox("Time of Day", ["dawn", "morning", "golden hour", "noon", "evening"])
    weather = st.selectbox("Weather", ["clear", "morning fog", "light rain", "overcast"])
    season = st.selectbox("Season", ["spring", "summer", "autumn", "winter"])
    focal_mm = st.slider("Focal Length (mm)", 24, 85, 50)
    shot = st.selectbox("Shot Type", ["eye-level street view", "slight 3/4 angle", "close façade detail"])
    extra_notes = st.text_area("Optional Notes", height=80)

    if st.button("Assemble Prompt"):
        prompt, negative = assemble_prompt(world, district, shop_type, style_pack,
                                           time_of_day, weather, season, focal_mm, shot, extra_notes)
        st.session_state["assembled"] = {"prompt": prompt, "negative": negative,
                                         "world": world, "style_pack_name": style_pack_name}

    if "assembled" in st.session_state:
        st.subheader("Prompt")
        st.code(st.session_state["assembled"]["prompt"])
        st.subheader("Negative Prompt")
        st.code(st.session_state["assembled"]["negative"])

    img_file = st.file_uploader("Upload generated image", type=["png","jpg","jpeg"])
    notes = st.text_area("Registry Notes", height=80)
    if st.button("Save to Register", type="primary"):
        if "assembled" not in st.session_state:
            st.error("Assemble a prompt first.")
        else:
            a = st.session_state["assembled"]
            entry = {
                "id": new_id("OVM" if a["world"]=="Overmorrow" else "SVN"),
                "world": a["world"],
                "building_name": building_name,
                "shop_type": shop_type,
                "style_pack": a["style_pack_name"],
                "prompt": a["prompt"],
                "negative_prompt": a["negative"],
                "notes": notes,
                "image_path": ""
            }
            if img_file:
                ext = os.path.splitext(img_file.name)[1]
                path = os.path.join(IMG_DIR, entry["id"]+ext)
                with open(path,"wb") as f:
                    f.write(img_file.read())
                entry["image_path"] = path
            data = load_registry()
            data.append(entry)
            save_registry(data)
            st.success(f"Saved {entry['building_name']} ({entry['id']})")

with tabs[1]:
    data = load_registry()
    st.caption(f"{len(data)} entries")
    for e in data[::-1]:
        with st.expander(f"{e['building_name']} – {e['shop_type']} [{e['world']}]"):
            st.image(e["image_path"]) if e["image_path"] else st.write("No image")
            st.code(e["prompt"])
            st.write(e["notes"] or "")
