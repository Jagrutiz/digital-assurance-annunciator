# Digital Assurance — Automated Testing for Next-Gen Annunciator Products

## Industry Partner
General Industrial Controls Pvt. Ltd. (GIC), Pune
Document Reference: 4801CON001

## Project Overview
An AI-powered automated testing framework for GIC's 8-channel
industrial annunciator panels. Replaces manual factory acceptance
testing with an intelligent, end-to-end automated system.

## Features
- Google Gemini 1.5 Flash AI for test case generation
- 8-channel virtual annunciator panel with real-time LED simulation
- GIC V8.0 compatible interface (NO/NC, G1/G2, A-4 alarm sequence)
- Jig controls: TEST, MUT, ACK, RST (JAAR-FUN18-02 matching)
- RS485 Modbus serial communication layer
- SQLite database logging
- Automated GIC-branded PDF report generation
- Industrial alarm sound system (pygame)
- Proteus Professional + Arduino UNO hardware simulation

## Tech Stack
- Python 3.11
- PyQt5 5.15.2
- Google Gemini AI API
- SQLite3
- ReportLab
- pyserial
- pygame + numpy
- Proteus Professional 8.13
- Arduino UNO (ATmega328P)

## Setup Instructions

### 1. Install dependencies
pip install PyQt5 google-generativeai reportlab pyserial pygame numpy

### 2. Add your Gemini API key
Open ai_analysis.py and replace YOUR_API_KEY_HERE with your key

### 3. Run the project
python gic_panel.py

## Project Structure
gic_panel.py        — Main UI and application controller
ai_analysis.py      — Gemini AI integration
database.py         — SQLite database operations
report.py           — PDF report generation
arduino_bridge.py   — Serial communication to Arduino/Proteus
sound_manager.py    — Industrial alarm sound system
annunciator.ino     — Arduino firmware for Proteus simulation

## Standards Compliance
- ISA-18.1 Alarm Management Standard
- IEC 62682 Alarm Systems for Process Industries
- GIC Process Sheet 4801CON001
- Jig: JAAR-FUN18-02

## Academic Details
Final Year Project — B.E. Electronics & Telecommunication
Wadia College of Engineering, Pune
Academic Year 2024-25
