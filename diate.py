# final_app.py
import streamlit as st
import math
import pandas as pd
import matplotlib.pyplot as plt
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
import tempfile
import random
from datetime import datetime
from PIL import Image, ImageDraw
import io
import os

def bmi(weight, height):
    return round(weight / ((height/100) ** 2), 2)

def calorie_calc(weight, height, age, gender, activity):
    bmr = 10*weight + 6.25*height - 5*age + (5 if gender == "Male" else -161)
    factors = {"Sedentary":1.2,"Lightly Active":1.375,"Moderately Active":1.55,"Very Active":1.725}
    return int(bmr * factors[activity])

def macro_split(calories, weight, goal):
    if goal == "Weight Loss":
        protein = weight*2.0
        fat = 0.25*calories/9
    elif goal == "Weight Gain":
        protein = weight*1.8
        fat = 0.3*calories/9
    else:
        protein = weight*1.5
        fat = 0.25*calories/9
    carbs = (calories - ((protein*4)+(fat*9)))/4
    return int(round(protein)), int(round(carbs)), int(round(fat))

def parse_input(text):
    return [i.strip() for i in text.split(",") if i.strip()]

def contains_keyword(item, keywords):
    if not item or not keywords:
        return False
    it = item.lower()
    return any(k.lower() in it for k in keywords)

# ---------------- Medical Filters ----------------
def get_forbidden_keywords(condition, allergies=None):
    forbidden = []
    cond = (condition or "").lower()
    if cond == "diabetes":
        forbidden += ["sugar","cake","cookie","chocolate","juice","honey","shake","white rice","maida"]
    elif cond == "pcos":
        forbidden += ["sugar","cake","cookie","milk","curd","paneer","cheese","butter","milkshake","lassi"]
    elif cond == "thyroid":
        forbidden += ["soy","tofu","broccoli","cauliflower","cabbage","kale","bok choy"]
    elif cond == "bp":
        forbidden += ["salt","pickles","chips","fried","samosa","processed","bacon","sausage","hotdog"]
    elif cond == "allergies" and allergies:
        forbidden += [a.lower() for a in allergies]
    return list(dict.fromkeys(forbidden))

def filter_meal_list(meals, forbidden):
    if not forbidden: 
        return meals
    return [m for m in meals if not contains_keyword(m, forbidden)]

# ---------------- Weekly Plan ----------------
def generate_weekly_plan(breakfast, lunch, dinner, snacks, days=7):
    week = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"][:days]
    plan=[]
    for day in week:
        plan.append({
            "Day": day,
            "Breakfast": random.choice(breakfast) if breakfast else "—",
            "Lunch": random.choice(lunch) if lunch else "—",
            "Dinner": random.choice(dinner) if dinner else "—",
            "Snacks": random.choice(snacks) if snacks else "—"
        })
    return pd.DataFrame(plan)

# ---------------- PDF Generation ----------------
def create_background_pattern():
    """Create an attractive background pattern with health/food theme and return filepath."""
    bg_width, bg_height = 2480, 3508  # A4 at 300 DPI-like canvas
    img = Image.new('RGBA', (bg_width, bg_height), (248,249,250,255))
    draw = ImageDraw.Draw(img, 'RGBA')

    colors_list = [
        (132, 250, 176, 30),  # Mint green
        (143, 211, 244, 30),  # Sky blue
        (255, 193, 7, 25),    # Warm yellow
        (129, 212, 250, 30),  # Light blue
        (165, 214, 167, 30),  # Light green
    ]

    random.seed(42)
    for _ in range(50):
        x = random.randint(-200, bg_width + 200)
        y = random.randint(-200, bg_height + 200)
        radius = random.randint(100, 400)
        color = random.choice(colors_list)
        draw.ellipse([x-radius, y-radius, x+radius, y+radius], fill=color)

    # decorative corners
    for corner_x in [100, bg_width-100]:
        for i in range(5):
            y_offset = i * 40
            draw.ellipse([corner_x-30, 50+y_offset, corner_x+30, 120+y_offset], fill=(76,175,80,40))

    wave_color = (3,169,244,40)
    for i in range(8):
        x_offset = i * 60
        draw.ellipse([50+x_offset, bg_height-150, 150+x_offset, bg_height-50], fill=wave_color)
        draw.ellipse([bg_width-150-x_offset, bg_height-150, bg_width-50-x_offset, bg_height-50], fill=wave_color)

    tmpf = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
    img.convert("RGB").save(tmpf.name, 'PNG')
    tmpf.close()
    return tmpf.name

def save_pdf_with_border(user_info, bmi_val, calories, protein, carbs, fat, plan_df,
                         forbidden_keywords, allergy_text="", body_compition_selection="Normal",
                         bf_percent=0.0, muscle_percent=0.0, medical_note="", logo_path=None):
    """Creates an A4 portrait PDF with background, double border, left/right layout, chart, weekly table, etc."""
    width, height = A4
    filename = "weekly_diet_plan.pdf"
    c = canvas.Canvas(filename, pagesize=A4)

    # ---------------- Add Background Image ----------------
    try:
        bg_image = create_background_pattern()
        # draw background (fit to page)
        c.drawImage(bg_image, 0, 0, width=width, height=height, preserveAspectRatio=True, mask='auto')
        # optional: remove bg file after use
        try:
            os.remove(bg_image)
        except Exception:
            pass
    except Exception:
        c.setFillColor(colors.Color(0.97, 0.98, 0.99, alpha=1))
        c.rect(0, 0, width, height, fill=1, stroke=0)

    # overlay for readability
    c.setFillColor(colors.Color(1, 1, 1, alpha=0.85))
    c.rect(20, 20, width-40, height-40, fill=1, stroke=0)

    # borders
    c.setStrokeColor(colors.black)
    c.setLineWidth(2)
    c.rect(8, 8, width-16, height-16)   # Outer
    c.rect(15, 15, width-30, height-30) # Inner

    # corner accents
    c.setStrokeColor(colors.Color(0.52, 0.98, 0.69))
    c.setLineWidth(3)
    c.line(25, height-25, 80, height-25)
    c.line(25, height-25, 25, height-80)
    c.line(width-80, height-25, width-25, height-25)
    c.line(width-25, height-25, width-25, height-80)
    c.line(25, 25, 80, 25)
    c.line(25, 25, 25, 80)
    c.line(width-80, 25, width-25, 25)
    c.line(width-25, 25, width-25, 80)

    # ---------------- Left Side (Professional Info) ----------------
    left_x = 50
    y = height - 60

    c.setFillColor(colors.Color(0.52, 0.98, 0.69, alpha=0.3))
    c.roundRect(left_x-10, y-10, 500, 45, 10, fill=1, stroke=0)

    c.setFillColor(colors.Color(0.17, 0.24, 0.31))
    c.setFont("Helvetica-Bold", 18)
    c.drawString(left_x, y+10, "🍎 Weekly Diet Plan Report")
    c.setFont("Helvetica", 10)
    c.setFillColor(colors.darkgray)
    c.drawString(left_x, y-10 ,f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    y -= 50

    c.setStrokeColor(colors.Color(0.52, 0.98, 0.69))
    c.setLineWidth(1.5)
    c.line(left_x, y, left_x+480, y)
    y -= 15

    # Nutrition summary box
    c.setFillColor(colors.Color(0.95, 0.97, 1, alpha=0.8))
    c.roundRect(left_x-10, y-50, 500, 65, 8, fill=1, stroke=0)

    c.setFillColor(colors.Color(0.17, 0.24, 0.31))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(left_x, y, "📊 Nutrition Summary:")
    c.setFont("Helvetica", 10)
    y -= 16
    c.drawString(left_x, y, f"BMI: {bmi_val}    Calories/day (adjusted): {calories} kcal")
    y -= 14
    c.drawString(left_x, y, f"Macros (g/day): Protein {protein} | Carbs {carbs} | Fat {fat}")
    y -= 20

    if medical_note:
        c.setFillColor(colors.Color(1, 0.95, 0.8, alpha=0.9))
        c.roundRect(left_x-10, y-20, 500, 28, 6, fill=1, stroke=0)
        c.setFont("Helvetica", 9)
        c.setFillColor(colors.Color(0.8, 0.4, 0))
        c.drawString(left_x, y-8, f"ℹ️ Note: {medical_note}")
        c.setFillColor(colors.black)
        y -= 28
    else:
        y -= 8

    # Macro Chart (matplotlib) -> save to temp and draw
    fig, ax = plt.subplots(figsize=(4,2))
    ax.bar(["Protein","Carbs","Fat"], [protein, carbs, fat])
    ax.set_title("Macro Distribution (g/day)", fontsize=10)
    ax.set_xticks([0,1,2])
    plt.tight_layout()
    tmpf = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
    plt.savefig(tmpf.name, bbox_inches='tight')
    plt.close(fig)
    tmpf.close()
    # draw chart on PDF
    c.drawImage(tmpf.name, left_x, y-90, width=200, height=90)
    try:
        os.remove(tmpf.name)
    except Exception:
        pass
    y -= 110

    # ---------------- Weekly Meal Table (Auto-fit to Page Width) ----------------
    table_start_y = y

    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(colors.Color(0.17, 0.24, 0.31))
    c.drawString(left_x, table_start_y + 15, "🗓️ Weekly Meal Schedule")

    c.setFont("Helvetica", 9)
    table_start_y -= 5

    row_height = 16

    # REVISED: Auto-fit table width to page width
    available_width = (width - 2*left_x)
    col_widths = [0.16*available_width, 0.26*available_width, 0.24*available_width, 0.24*available_width, 0.10*available_width]

    headers = ["Day","Breakfast","Lunch","Dinner","Snacks"]

    # Compute x positions
    x_positions = [left_x]
    for w in col_widths[:-1]:
        x_positions.append(x_positions[-1] + w)

    num_rows = len(plan_df) + 1
    table_height = row_height * num_rows

    c.setLineWidth(0.5)
    c.setStrokeColor(colors.Color(0.52, 0.98, 0.69))

    min_bottom = 80
    if table_start_y - table_height < min_bottom:
        available_space = table_start_y - min_bottom
        row_height = max(12, available_space / num_rows)
        table_height = row_height * num_rows

    # Table White Background
    c.setFillColor(colors.white)
    c.rect(left_x, table_start_y - table_height, sum(col_widths), table_height, fill=1, stroke=0)

    # Horizontal Lines
    for i in range(num_rows+1):
        c.line(left_x, table_start_y - i*row_height, left_x + sum(col_widths), table_start_y - i*row_height)

    # Vertical Lines
    for x in x_positions + [left_x + sum(col_widths)]:
        c.line(x, table_start_y, x, table_start_y - table_height)

    # Header Background
    c.setFillColor(colors.Color(0.52, 0.98, 0.69, alpha=0.5))
    c.rect(left_x, table_start_y - row_height, sum(col_widths), row_height, fill=1, stroke=0)

    # Write Headers
    c.setFillColor(colors.Color(0.17, 0.24, 0.31))
    c.setFont("Helvetica-Bold", 9)
    for j, h in enumerate(headers):
        c.drawString(x_positions[j] + 4, table_start_y - row_height + 4, h)

    # Table Data Rows
    c.setFont("Helvetica", 9)
    for i, row in plan_df.iterrows():

        # alternate background shading
        if i % 2 == 0:
            c.setFillColor(colors.Color(0.96, 0.98, 1, alpha=0.6))
            c.rect(left_x, table_start_y - row_height*(i+2), sum(col_widths), row_height, fill=1, stroke=0)

        for j, col in enumerate(headers):
            text = str(row[col])

            # Highlight forbidden & allergy terms
            text_color = colors.Color(0.17, 0.24, 0.31)
            if any(k in text.lower() for k in forbidden_keywords):
                text_color = colors.red
            elif allergy_text and any(a.strip().lower() in text.lower() for a in allergy_text.split(",")):
                text_color = colors.orange

            c.setFillColor(text_color)

            # Truncate text based on new column width
            max_chars = int(col_widths[j] / 6.2)
            text = text if len(text) <= max_chars else text[:max_chars-3] + "..."

            c.drawString(x_positions[j] + 4, table_start_y - row_height*(i+2) + 4, text)

    c.setFillColor(colors.black)

    # ---------------- Right Side (Personal Info & Body Comp Box) ----------------
    right_x = width/2 + 20
    y_right = height - 60

    c.setFillColor(colors.Color(0.98, 0.95, 1, alpha=0.8))
    c.roundRect(right_x-10, y_right-160, 240, 170, 10, fill=1, stroke=0)

    c.setFillColor(colors.Color(0.17, 0.24, 0.31))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(right_x, y_right, "👤 Personal Info")

    c.setStrokeColor(colors.Color(0.56, 0.56, 0.98))
    c.setLineWidth(2)
    c.line(right_x, y_right-5, right_x+120, y_right-5)

    y_right -= 18
    c.setFont("Helvetica", 10)
    for key, val in user_info.items():
        c.setFillColor(colors.Color(0.3, 0.3, 0.3))
        c.drawString(right_x, y_right, f"{key}: {val}")
        y_right -= 14

    # Body Composition box
    y_right -= 10
    c.setFillColor(colors.Color(1, 0.95, 0.85, alpha=0.8))
    box_height = 60
    if bf_percent > 0:
        box_height += 12
    if muscle_percent > 0:
        box_height += 12
    c.roundRect(right_x-10, y_right-box_height-5, 240, box_height+10, 10, fill=1, stroke=0)

    c.setFillColor(colors.Color(0.17, 0.24, 0.31))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(right_x, y_right, "💪 Body Composition")
    y_right -= 14

    c.setFont("Helvetica", 9)
    c.setFillColor(colors.Color(0.3, 0.3, 0.3))
    c.drawString(right_x, y_right, f"Selection: {body_compition_selection}")
    y_right -= 12
    if bf_percent and bf_percent > 0:
        fat_weight = round((bf_percent/100.0) * user_info.get("Weight", 0), 2)
        c.drawString(right_x, y_right, f"Body Fat %: {bf_percent} %   Fat: {fat_weight} kg")
        y_right -= 12
    if muscle_percent and muscle_percent > 0:
        muscle_weight = round((muscle_percent/100.0) * user_info.get("Weight", 0), 2)
        c.drawString(right_x, y_right, f"Muscle %: {muscle_percent} %   Muscle: {muscle_weight} kg")
        y_right -= 12

    # ---------------- Footer with styled disclaimer ----------------
    footer_y = 35
    c.setFillColor(colors.Color(1, 0.95, 0.9, alpha=0.7))
    c.roundRect(left_x-15, footer_y-10, width-100, 25, 8, fill=1, stroke=0)

    c.setFont("Helvetica-Oblique", 8)
    c.setFillColor(colors.Color(0.6, 0.3, 0))
    disclaimer_text = "⚠️ This is only a prediction for your wellness journey. For personalized medical advice, consult a licensed healthcare professional."
    c.drawString(left_x-10, footer_y, disclaimer_text)

    c.setFont("Helvetica-Bold", 7)
    c.setFillColor(colors.Color(0.4, 0.4, 0.4))
    c.drawString(width-120, footer_y-5, "AI Diet Planner v1.0")

    c.setFillColor(colors.black)
    c.save()
    return filename

# ---------------- Background Styling ----------------
def set_background():
    st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 25%, #f093fb 50%, #4facfe 75%, #00f2fe 100%);
        background-size: 400% 400%;
        animation: gradientShift 15s ease infinite;
    }
    @keyframes gradientShift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    .stApp::before {
        content: '';
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(255, 255, 255, 0.85);
        z-index: -1;
    }
    h1 {
        color: #2c3e50;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
        font-weight: 700 !important;
        padding: 20px;
        background: linear-gradient(120deg, #84fab0 0%, #8fd3f4 100%);
        border-radius: 15px;
        text-align: center;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
        background-image: linear-gradient(rgba(255,255,255,0.9), rgba(255,255,255,0.9)),
                          url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><text y="50" font-size="40">🥗🍎🥑</text></svg>');
    }
    [data-testid="stSidebar"] h2 {
        color: #2c3e50;
        font-weight: 600;
    }
    .stTextInput input, .stNumberInput input, .stTextArea textarea {
        background-color: rgba(255, 255, 255, 0.95) !important;
        border: 2px solid #84fab0 !important;
        border-radius: 10px !important;
        padding: 10px !important;
    }
    .stSelectbox select {
        background-color: rgba(255, 255, 255, 0.95) !important;
        border: 2px solid #8fd3f4 !important;
        border-radius: 10px !important;
    }
    .stButton button {
        background: linear-gradient(120deg, #84fab0 0%, #8fd3f4 100%) !important;
        color: #2c3e50 !important;
        font-weight: 600 !important;
        border: none !important;
        border-radius: 25px !important;
        padding: 15px 30px !important;
        font-size: 16px !important;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2) !important;
        transition: all 0.3s ease !important;
    }
    .stButton button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(0,0,0,0.3) !important;
    }
    .stDataFrame {
        background-color: rgba(255, 255, 255, 0.95) !important;
        border-radius: 15px !important;
        padding: 10px !important;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1) !important;
    }
    .stAlert {
        background-color: rgba(255, 255, 255, 0.95) !important;
        border-radius: 10px !important;
        border-left: 5px solid #84fab0 !important;
    }
    h3 {
        color: #2c3e50;
        font-weight: 600;
        margin-top: 20px;
    }
    </style>
    """, unsafe_allow_html=True)

# ---------------- Streamlit App ----------------
st.set_page_config(page_title="AI Diet Planner", layout="wide", page_icon="🍎")
set_background()

st.title("🍎 AI-Based Diet Recommendation — Weekly Plan")

with st.sidebar:
    st.header("👤 User Info")
    name = st.text_input("Name", "")
    phone = st.text_input("Phone Number", "")
    age = st.number_input("Age", 12, 90, value=25)
    gender = st.selectbox("Gender", ["Male", "Female"])
    weight = st.number_input("Weight (kg)", 25.0, 200.0, value=65.0)
    height = st.number_input("Height (cm)", 120.0, 220.0, value=170.0)
    activity = st.selectbox("Activity Level", ["Sedentary","Lightly Active","Moderately Active","Very Active"])
    goal = st.selectbox("Goal", ["Weight Loss","Weight Gain","Maintain Weight"])
    preference = st.selectbox("Diet Type", ["Veg","Non Veg","Vegan"])

st.markdown("### 🍽️ Enter your meal options (comma separated)")
b_text = st.text_area("Breakfast options", value="oats,idli,poha,dosa")
l_text = st.text_area("Lunch options", value="dal rice,veg pulao,roti sabzi,chicken rice")
d_text = st.text_area("Dinner options", value="roti sabzi,soup,grilled chicken,fish curry")
s_text = st.text_area("Snacks options", value="fruits,nuts,yogurt,sprouts")

condition = st.selectbox("🏥 Medical Condition", ["None", "Diabetes", "PCOS", "Thyroid", "BP"])

st.markdown("### 💪 Body Composition")
body_comp = st.radio(
    "Body Composition Type:",
    ["Normal (no change)",
     "High Body Fat (-200 kcal)",
     "High Muscle Mass (+150 kcal)",
     "High Bone Density (no kcal, +15 g protein)"]
)

st.markdown("*Optional:* enter measured percentages (if available) — used to compute fat/muscle weight in PDF")
bf_percent = st.number_input("Body Fat % (optional, 0 if unknown)", min_value=0.0, max_value=80.0, value=0.0, step=0.1)
muscle_percent = st.number_input("Muscle Mass % (optional, 0 if unknown)", min_value=0.0, max_value=80.0, value=0.0, step=0.1)

has_allergy = st.radio("⚠️ Do you have any allergy?", ["No", "Yes"], index=0)
allergy_text = ""
user_allergies = []
if has_allergy == "Yes":
    allergy_text = st.text_input("Enter allergy items (comma separated)", value="")
    user_allergies = parse_input(allergy_text)

generate = st.button("🎯 Generate 7-Day Plan & PDF")

medical_calorie_map = {
    "None": 0,
    "Diabetes": -100,
    "PCOS": -150,
    "Thyroid": +50,
    "BP": -80
}

body_comp_effects = {
    "Normal (no change)": {"cal":0, "prot":0},
    "High Body Fat (-200 kcal)": {"cal": -200, "prot":0},
    "High Muscle Mass (+150 kcal)": {"cal": +150, "prot":0},
    "High Bone Density (no kcal, +15 g protein)": {"cal": 0, "prot": +15}
}

if generate:
    breakfast_list = parse_input(b_text)
    lunch_list = parse_input(l_text)
    dinner_list = parse_input(d_text)
    snacks_list = parse_input(s_text)

    forbidden = get_forbidden_keywords(condition, user_allergies)

    if preference.lower() == "veg":
        forbidden += ["chicken","fish","egg","eggs","mutton","meat","pork","prawn","shrimp","crab"]
    elif preference.lower() == "vegan":
        forbidden += ["chicken","fish","egg","eggs","mutton","meat","pork","prawn","shrimp","crab",
                      "milk","curd","yogurt","paneer","cheese","butter","ghee"]

    forbidden = list(dict.fromkeys([f.lower() for f in forbidden if f]))

    filtered_breakfast = filter_meal_list(breakfast_list, forbidden)
    filtered_lunch = filter_meal_list(lunch_list, forbidden)
    filtered_dinner = filter_meal_list(dinner_list, forbidden)
    filtered_snacks = filter_meal_list(snacks_list, forbidden)

    if not any([filtered_breakfast, filtered_lunch, filtered_dinner, filtered_snacks]):
        st.warning("After applying filters, no meals remain. Please add safe meal options.")
        # provide default safe fallback so app continues
        filtered_breakfast = breakfast_list or ["—"]
        filtered_lunch = lunch_list or ["—"]
        filtered_dinner = dinner_list or ["—"]
        filtered_snacks = snacks_list or ["—"]

    bmi_val = bmi(weight, height)
    base_calories = calorie_calc(weight, height, age, gender, activity)
    protein, carbs, fat = macro_split(base_calories, weight, goal)

    med_adj = medical_calorie_map.get(condition, 0)
    bc_effect = body_comp_effects.get(body_comp, {"cal":0,"prot":0})
    bc_cal_adj = bc_effect["cal"]
    bc_prot_adj = bc_effect["prot"]

    final_calories = base_calories + med_adj + bc_cal_adj
    final_protein = protein + bc_prot_adj

    fat_weight = None
    muscle_weight = None
    if bf_percent and bf_percent > 0:
        fat_weight = round((bf_percent/100.0) * weight, 2)
    if muscle_percent and muscle_percent > 0:
        muscle_weight = round((muscle_percent/100.0) * weight, 2)

    prot_kcal = final_protein * 4
    orig_fat_kcal = fat * 9
    scale = final_calories / base_calories if base_calories > 0 else 1.0
    final_fat = int(round((fat * scale)))
    fat_kcal = final_fat * 9
    remaining_kcal = max(final_calories - (prot_kcal + fat_kcal), 0)
    final_carbs = int(round(remaining_kcal / 4.0))

    plan_df = generate_weekly_plan(filtered_breakfast, filtered_lunch, filtered_dinner, filtered_snacks)

    user_info = {
        "Name": name or "—",
        "Phone": phone or "—",
        "Age": age,
        "Gender": gender,
        "Weight": weight,
        "Height": height,
        "Activity": activity,
        "Goal": goal,
        "Diet Type": preference
    }

    applied_notes = []
    if med_adj != 0:
        applied_notes.append(f"{condition}: {med_adj:+d} kcal")
    if bc_cal_adj != 0 or bc_prot_adj != 0:
        parts = []
        if bc_cal_adj != 0:
            parts.append(f"{bc_cal_adj:+d} kcal")
        if bc_prot_adj != 0:
            parts.append(f"{bc_prot_adj:+d} g protein")
        applied_notes.append(f"{body_comp} ({'; '.join(parts)})")
    applied_note_text = " | ".join(applied_notes)

    st.subheader(f"📊 BMI: {bmi_val}")
    st.write(f"Base Calories: {base_calories} kcal → Final Calories (after adjustments): **{final_calories} kcal**")
    st.write(f"Macros (g/day): Protein **{final_protein}**, Carbs **{final_carbs}**, Fat **{final_fat}**")
    if applied_note_text:
        st.info(f"Adjustments applied: {applied_note_text}")
        
    st.subheader("🗓 7-Day Meal Plan")
    st.dataframe(plan_df)

    # Generate PDF
    pdf_file = save_pdf_with_border(
        user_info=user_info,
        bmi_val=bmi_val,
        calories=final_calories,
        protein=final_protein,
        carbs=final_carbs,
        fat=final_fat,
        plan_df=plan_df,
        forbidden_keywords=forbidden,
        allergy_text=allergy_text,
        body_compition_selection=body_comp,
        bf_percent=bf_percent,
        muscle_percent=muscle_percent,
        medical_note=applied_note_text
    )

    with open(pdf_file, "rb") as f:
        st.download_button("📥 Download PDF Report", f, file_name="Weekly_Diet_Plan.pdf", mime="application/pdf")
