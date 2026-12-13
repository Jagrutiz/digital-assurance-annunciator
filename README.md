# Digital Assurance: AI-Driven Automated Testing for Industrial Annunciator Panels

Final year project built with General Industrial Controls (GIC), Pune, 2025–2026. B.E. Electronics & Telecommunication Engineering, Wadia College of Engineering, Pune (SPPU).

## Overview

Industrial annunciator panels are checked by hand before they leave the factory. This is slow and easy to get wrong.

This project replaces that manual testing with a software system. A virtual 8-channel panel is tested automatically, and the Google Gemini API writes the test cases. Results are saved in a database and turned into PDF reports.

**Estimated time saving:** a manual functional check of one 8-channel panel (setup, channel checks, button tests and writing the result sheet) takes roughly 20 to 35 minutes by my step-by-step estimate. The automated cycle runs in under half a minute, so the saving is over 95%. This is an estimate from the test steps and the code, not a formal measurement.

## Features

- AI-generated test cases using the Google Gemini API
- Virtual 8-channel annunciator panel (PyQt5) with live LED simulation
- Support for NO/NC contacts and standard alarm sequences
- Test jig controls: TEST, MUTE, ACK, RESET
- SQLite logging of every test run
- Automatic PDF test reports (ReportLab)
- Alarm sound system (pygame)
- Optional serial-communication simulation (RS485/Modbus style) for extending the system

## Tech Stack

Python 3.11 · PyQt5 · Google Gemini API · SQLite3 · ReportLab · pyserial · pygame · NumPy

## How It Works

1. The virtual panel shows 8 channels, which behave like a real panel.
2. The Gemini API generates test cases for the alarm behaviour.
3. The system runs each test and records pass or fail in SQLite.
4. A PDF report is generated from the stored results.

## Project Structure

| File | Purpose |
|---|---|
| `gic_panel.py` | Main application and user interface |
| `ai_analysis.py` | Gemini API integration for test generation |
| `database.py` | SQLite database operations |
| `report.py` | PDF report generation |
| `sound_manager.py` | Alarm sound system |
| `arduino_bridge.py` | Optional serial communication layer |

## Setup

1. Install the dependencies:
   ```
   pip install PyQt5 google-generativeai reportlab pyserial pygame numpy
   ```
2. Add your own Gemini API key in `ai_analysis.py`. Never upload your real key to GitHub.
3. Run the project:
   ```
   python gic_panel.py
   ```

## Standards Referenced

- ISA-18.1 (Alarm Management)
- IEC 62682 (Alarm Systems for the Process Industries)

## Author

Jagruti Zunjarrao
[LinkedIn](https://www.linkedin.com/in/jagruti-zunjarrao-b89b90339) · jagrutizunjarrao31@gmail.com
