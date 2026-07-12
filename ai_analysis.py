import google.generativeai as genai
import random

GEMINI_API_KEY = "YOUR_API_KEY_HERE"  # Add your key here

def get_ai_analysis(test_results):
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-3.5-flash')
        results_text = ""
        for i, r in enumerate(test_results):
            results_text += "CH" + str(i+1) + " " + r['alarm'] + ": " + r['value'] + " - " + r['result'] + "\n"
        prompt = "You are a GIC Pune industrial engineer. Analyze these annunciator test results and give a 3-4 line professional report:\n" + results_text
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        passed = sum(1 for r in test_results if r['result'] == 'PASS')
        failed = len(test_results) - passed
        failed_list = [r['alarm'] for r in test_results if r['result'] == 'FAIL']
        if failed == 0:
            return "GIC Report: All 8 channels passed. System fully operational and safe."
        else:
            return "GIC Report: " + str(failed) + " fault(s) in: " + str(failed_list) + ". Immediate inspection needed."

def generate_ai_test_cases(sensor_data):
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-3.5-flash')
        sensor_info = ""
        for i, (name, data) in enumerate(sensor_data.items()):
            sensor_info += "CH" + str(i+1) + ": " + name + " normal=" + data['normal_range'] + " " + data['unit'] + "\n"
        prompt = "For these 8 industrial sensors, decide FAULTY or NORMAL for each. Usually 2-4 are faulty. Reply ONLY like this exact format:\nCHANNEL_1: FAULTY\nCHANNEL_2: NORMAL\netc.\n\nSensors:\n" + sensor_info
        response = model.generate_content(prompt)
        lines = response.text.strip().split('\n')
        decisions = []
        for line in lines:
            if 'FAULTY' in line.upper():
                decisions.append(True)
            elif 'NORMAL' in line.upper():
                decisions.append(False)
        while len(decisions) < 8:
            decisions.append(random.choice([True, False]))
        return decisions[:8]
    except Exception as e:
        print("AI error:", e)
        return [random.choice([True, True, False]) for _ in range(8)]