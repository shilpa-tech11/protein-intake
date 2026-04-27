from flask import Flask, render_template, request, send_file
from PIL import Image, ImageDraw
import sqlite3
from twilio.rest import Client

app = Flask(__name__)

# ---------------- TWILIO CONFIG ----------------
ACCOUNT_SID = "your_account_sid"
AUTH_TOKEN = "your_auth_token"
TWILIO_NUMBER = "whatsapp:+14155238886"  # sandbox number

client = Client(ACCOUNT_SID, AUTH_TOKEN)

# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (name TEXT, number TEXT, gender TEXT, age INT,
                  height REAL, weight REAL, goal TEXT,
                  activity TEXT, diet TEXT, protein REAL)''')
    conn.commit()
    conn.close()

init_db()

# ---------------- CALCULATIONS ----------------
def calculate_bmi(weight, height):
    height_m = height / 100
    return round(weight / (height_m ** 2), 2)

def calculate_protein(weight, bmi, goal, activity):
    if bmi < 18.5:
        base = 1.8
    elif bmi < 25:
        base = 1.6
    else:
        base = 1.4

    if goal == "muscle_gain":
        base += 0.4
    elif goal == "fat_loss":
        base -= 0.2

    activity_map = {"low": 0.9, "moderate": 1.0, "high": 1.2}
    return round(weight * base * activity_map[activity], 2)

# ---------------- WHATSAPP FUNCTION ----------------
def send_whatsapp(number, name, protein):
    try:
        message = client.messages.create(
            from_=TWILIO_NUMBER,
            body=f"Hi {name}! Your daily protein intake is {protein}g 💪\nShare this with your friends!",
            to=f"whatsapp:+91{number}"
        )
        print("Message sent:", message.sid)
    except Exception as e:
        print("WhatsApp Error:", e)

# ---------------- ROUTES ----------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/form', methods=['POST'])
def form():
    name = request.form['name']
    number = request.form['number']

    if not number.isdigit() or len(number) != 10:
        return "Enter valid 10-digit mobile number!"

    return render_template('form.html', name=name, number=number)

@app.route('/result', methods=['POST'])
def result():
    data = request.form

    name = data['name']
    number = data['number']
    weight = float(data['weight'])
    height = float(data['height'])
    goal = data['goal']
    activity = data['activity']
    diet = data['diet']

    bmi = calculate_bmi(weight, height)
    protein = calculate_protein(weight, bmi, goal, activity)

    # Save to DB
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?,?)",
              (name, number, data['gender'], data['age'],
               height, weight, goal, activity, diet, protein))
    conn.commit()
    conn.close()

    # Generate image
    img = Image.new('RGB', (600, 350), color=(240, 248, 255))
    d = ImageDraw.Draw(img)

    d.text((50, 50), f"Name: {name}", fill=(0, 0, 0))
    d.text((50, 120), f"BMI: {bmi}", fill=(0, 0, 0))
    d.text((50, 180), f"Protein: {protein} g/day", fill=(0, 0, 0))

    img.save("static/result.png")

    # Send WhatsApp message
    send_whatsapp(number, name, protein)

    # Protein sources
    if diet == "veg":
        sources = ["Paneer", "Tofu", "Dal", "Chickpeas", "Soy"]
    else:
        sources = ["Chicken", "Eggs", "Fish", "Milk", "Yogurt"]

    return render_template('result.html',
                           protein=protein,
                           bmi=bmi,
                           sources=sources,
                           message="WhatsApp message sent successfully!")

@app.route('/download')
def download():
    return send_file("static/result.png", as_attachment=True)

# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)
