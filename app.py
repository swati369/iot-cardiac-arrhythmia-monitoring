from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
import numpy as np
import pickle
import requests
import telepot
from datetime import datetime
from database import init_db, hash_password, verify_password
from encryption import qse
import os

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this in production

# Initialize database
init_db()

# Load ML model
try:
    knn = pickle.load(open("model/model.pkl", "rb"))
except:
    knn = None
    print("Warning: Model file not found")

# Telegram bot setup
bot = telepot.Bot("8135652210:AAF2eQMUxFlJ8i_R5q2qdAJDaTBJ9jRVVYg")
ch_id = "5838279551"

# Telegram bot setup
patient = telepot.Bot("8263851167:AAFlUDuslAprJS-QKPmrcsCPPwin1CJT7Gg")
ch_idp = "5495071688"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        try:
            conn = sqlite3.connect('health_monitoring.db')
            c = conn.cursor()
            c.execute("INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                     (username, email, hash_password(password)))
            conn.commit()
            conn.close()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username or email already exists!', 'error')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect('health_monitoring.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = c.fetchone()
        conn.close()
        
        if user and verify_password(password, user[3]):
            session['user_id'] = user[0]
            session['username'] = user[1]
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('health_monitoring.db')
    c = conn.cursor()
    c.execute('''SELECT * FROM patient_data 
                 WHERE user_id = ? ORDER BY created_at DESC LIMIT 10''', 
              (session['user_id'],))
    records = c.fetchall()
    conn.close()
    
    return render_template('dashboard.html', records=records)

@app.route('/prediction', methods=['GET', 'POST'])
def prediction():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        # Get form data
        name = request.form['name']
        age = int(request.form['age'])
        gender = request.form['Gender']
        height = float(request.form['height'])
        weight = float(request.form['Weight'])
        ecg = float(request.form['ECG'])
        heart_rate = int(request.form['Heart_Rate'])
        temperature = float(request.form['Temperature'])
        his = int(request.form['his'])
        
        # Prepare data for prediction
        gender_num = 1 if gender.lower() == 'male' else 0
        data = np.array([[age, gender_num, height, weight, ecg, heart_rate, temperature]])
        
        # Make prediction
        if knn:
            my_prediction = knn.predict(data)
            result = my_prediction[0]
        else:
            # Fallback if model not available
            result = 1  # Default to normal
        
        # Calculate deviation
        avg = 367.2
        cent = abs(float(ecg) - avg) / avg * 100
        cent = f"{cent:.2f}"
        
        # Classify risk
        risk = classify_risk(result)
        condition = get_condition_name(result)
        
        # Encrypt sensitive data
        sensitive_data = {
            'name': name,
            'age': age,
            'gender': gender,
            'ecg': ecg,
            'heart_rate': heart_rate,
            'temperature': temperature,
            'prediction': int(result)
        }
        
        encryption_key, salt = qse.derive_key(session['username'] + str(session['user_id']))
        encrypted_data = qse.encrypt_data(sensitive_data, encryption_key)
        
        # Store in database
        conn = sqlite3.connect('health_monitoring.db')
        c = conn.cursor()
        c.execute('''INSERT INTO patient_data 
                    (user_id, name, age, gender, height, weight, ecg_data, 
                     heart_rate, temperature, history_cardiac, prediction_result, 
                     risk_level, deviation_percentage, encrypted_data)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                 (session['user_id'], name, age, gender, height, weight, str(ecg),
                  heart_rate, temperature, his, condition, risk[0], cent, encrypted_data))
        conn.commit()
        conn.close()
        
        # Send alert if abnormal
        if result != 1:
            history_text = "Cardiac Arrest Happened" if his == 1 else "No Previous Cardiac Arrest Happened"
            bot.sendMessage(ch_id, 
                f"🚨 ALERT - Abnormal ECG Detected\n"
                f"Name: {name}\n"
                f"Age: {age}\n"
                f"Gender: {gender}\n"
                f"ECG: {ecg}\n"
                f"Heart Rate: {heart_rate}\n"
                f"Temperature: {temperature}\n"
                f"Risk Level: {risk[0]}\n"
                f"Condition: {condition}\n"
                f"Deviation: {cent}%\n"
                f"History: {history_text}")

            patient.sendMessage(ch_idp, 
                f"🚨 ALERT - Abnormal ECG Detected\n"
                f"Name: {name}\n"
                f"Age: {age}\n"
                f"Gender: {gender}\n"
                f"ECG: {ecg}\n"
                f"Heart Rate: {heart_rate}\n"
                f"Temperature: {temperature}\n"
                f"Risk Level: {risk[0]}\n"
                f"Condition: {condition}\n"
                f"Deviation: {cent}%\n"
                f"History: {history_text}")
        
        return render_template('result.html', 
                             name=name,
                             age=age,
                             gender=gender,
                             ecg=ecg,
                             heart_rate=heart_rate,
                             temperature=temperature,
                             result=condition,
                             risk_level=risk[0],
                             recommendations=risk[1:],
                             deviation=cent,
                             history="Cardiac Arrest Happened" if his == 1 else "No Previous Cardiac Arrest Happened")
    data = requests.get("https://api.thingspeak.com/channels/3141060/feeds.json?api_key=1UET3AK4EB2QPOR5&results=2")
    hb = data.json()['feeds'][-1]['field1']
    temp = data.json()['feeds'][-1]['field2']
    ecg = data.json()['feeds'][-1]['field3']
    return render_template('prediction.html',hb=hb,temp=temp,ecg=ecg)

def classify_risk(result):
    if result in [5, 6, 7, 8, 9, 10]:
        return ["LOW", 
                "Regular Checkups: Continue periodic monitoring of heart health.",
                "Avoid Excessive Stimulants: Limit caffeine and energy drinks.",
                "Regular Exercise: Incorporate moderate physical activity.",
                "Balanced Diet: Focus on heart-healthy foods."]
    elif result in [2, 3, 4, 14]:
        return ["HIGH", 
                "Monitor Symptoms Closely: Be alert to warning signs.",
                "Follow Medication Plans: Adhere to prescribed treatments.",
                "Stress Management: Practice relaxation techniques.",
                "Quit Smoking: Eliminate tobacco use."]
    elif result in [15, 16]:
        return ["MODERATE", 
                "Immediate Medical Attention: Seek urgent care if needed.",
                "Restrict Strenuous Activities: Avoid overexertion.",
                "Low-Sodium Diet: Minimize salt intake.",
                "Weight Management: Maintain healthy weight."]
    else:
        return ["NO RISK", "Continue healthy lifestyle habits."]

def get_condition_name(result):
    conditions = {
        1: 'Normal',
        2: 'Ischemic changes (Coronary Artery)',
        3: 'Old Anterior Myocardial Infarction',
        4: 'Old Inferior Myocardial Infarction',
        5: 'Sinus tachycardia',
        6: 'Ventricular Premature Contraction (PVC)',
        7: 'Supraventricular Premature Contraction',
        8: 'Left bundle branch block',
        9: 'Right bundle branch block',
        10: 'Left ventricle hypertrophy',
        14: 'Atrial Fibrillation or Flutter',
        15: 'Other Condition 1',
        16: 'Other Condition 2'
    }
    return conditions.get(result, 'Unknown Condition')

@app.route('/api/health_data')
def get_health_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        # Fetch real-time data from ThingSpeak
        data = requests.get("https://api.thingspeak.com/channels/3141060/feeds.json?api_key=1UET3AK4EB2QPOR5&results=2")
        hb = data.json()['feeds'][-1]['field1']
        temp = data.json()['feeds'][-1]['field2']
        ecg = data.json()['feeds'][-1]['field3']
        
        return jsonify({
            'heart_rate': hb,
            'temperature': temp,
            'ecg': ecg,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)