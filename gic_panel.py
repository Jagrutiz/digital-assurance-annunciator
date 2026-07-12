import sys
import random
import json
import os
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from database import init_db, save_result, clear_results
from report import generate_report
from ai_analysis import get_ai_analysis, generate_ai_test_cases
from sound_manager import SoundManager

BASE_DIR    = "C:\\Users\\panka\\OneDrive\\Desktop\\annunciator"
STATUS_FILE = os.path.join(BASE_DIR, "led_status.json")

SENSOR_DATA = {
    "PRESSURE HIGH": {
        "unit": "PSI", "normal_range": "50-100",
        "fault_min": 130, "fault_max": 180,
        "normal_min": 60, "normal_max": 95,
        "default_contact": "NO", "default_group": "G1",
        "fault_reasons":  ["Pressure spike — pump overspeed",
                           "Outlet valve blocked",
                           "Pressure relief valve stuck closed"],
        "normal_reasons": ["Pressure stable within safe range",
                           "Pump running at rated speed"],
    },
    "TEMPERATURE HIGH": {
        "unit": "°C", "normal_range": "20-60",
        "fault_min": 85, "fault_max": 120,
        "normal_min": 25, "normal_max": 55,
        "default_contact": "NO", "default_group": "G1",
        "fault_reasons":  ["Cooling system failure",
                           "Heat exchanger fouling"],
        "normal_reasons": ["Temperature within limits"],
    },
    "FLOW RATE LOW": {
        "unit": "L/min", "normal_range": "80-150",
        "fault_min": 10, "fault_max": 40,
        "normal_min": 90, "normal_max": 140,
        "default_contact": "NC", "default_group": "G1",
        "fault_reasons":  ["Pipe blockage detected",
                           "Pump cavitation"],
        "normal_reasons": ["Flow rate within limits"],
    },
    "VOLTAGE DROP": {
        "unit": "V", "normal_range": "210-240",
        "fault_min": 150, "fault_max": 190,
        "normal_min": 215, "normal_max": 235,
        "default_contact": "NO", "default_group": "G2",
        "fault_reasons":  ["Grid voltage fluctuation",
                           "Overloaded circuit"],
        "normal_reasons": ["Voltage stable"],
    },
    "LEVEL CRITICAL": {
        "unit": "%", "normal_range": "30-80",
        "fault_min": 85, "fault_max": 99,
        "normal_min": 35, "normal_max": 75,
        "default_contact": "NO", "default_group": "G1",
        "fault_reasons":  ["Tank overflow risk",
                           "Float sensor failure"],
        "normal_reasons": ["Level within safe range"],
    },
    "SPEED FAULT": {
        "unit": "RPM", "normal_range": "1000-1500",
        "fault_min": 1800, "fault_max": 2200,
        "normal_min": 1050, "normal_max": 1450,
        "default_contact": "NO", "default_group": "G2",
        "fault_reasons":  ["Motor overspeed — governor failure",
                           "Speed encoder signal lost"],
        "normal_reasons": ["Motor speed within limits"],
    },
    "PH LEVEL": {
        "unit": "pH", "normal_range": "6.5-8.5",
        "fault_min": 9, "fault_max": 12,
        "normal_min": 7, "normal_max": 8,
        "default_contact": "NC", "default_group": "G2",
        "fault_reasons":  ["Chemical dosing pump failure",
                           "Contamination detected"],
        "normal_reasons": ["pH within safe limits"],
    },
    "VIBRATION": {
        "unit": "mm/s", "normal_range": "0-5",
        "fault_min": 8, "fault_max": 15,
        "normal_min": 1, "normal_max": 4,
        "default_contact": "NO", "default_group": "G2",
        "fault_reasons":  ["Bearing wear — excessive vibration",
                           "Pump imbalance detected"],
        "normal_reasons": ["Vibration within limits"],
    },
}


# ─────────────────────────────────────────────────────────────
# RELAY LED WIDGET
# ─────────────────────────────────────────────────────────────
class RelayLED(QWidget):
    def __init__(self, label, parent=None):
        super().__init__(parent)
        self.label = label
        self.state = "off"
        self.setFixedSize(155, 52)

    def set_active(self):
        self.state = "active"
        self.update()

    def set_off(self):
        self.state = "off"
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QBrush(QColor("#0F1B33")))
        p.setPen(QPen(QColor("#3A4A6B"), 1))
        p.drawRect(0, 0, self.width()-1, self.height()-1)
        cx, cy, r = 16, 26, 9
        if self.state == "active":
            p.setBrush(QBrush(QColor("#FF0000")))
            p.setPen(QPen(QColor("#FF4444"), 1))
        else:
            p.setBrush(QBrush(QColor("#3A4A6B")))
            p.setPen(QPen(QColor("#2A3A5B"), 1))
        p.drawEllipse(cx-r, cy-r, r*2, r*2)
        p.setPen(QColor("#E8EAF0"))
        p.setFont(QFont("Segoe UI", 7))
        p.drawText(QRect(30, 4, 122, 44),
                   Qt.AlignVCenter | Qt.TextWordWrap,
                   self.label)


# ─────────────────────────────────────────────────────────────
# CHANNEL LED WIDGET
# ─────────────────────────────────────────────────────────────
class ChannelWidget(QWidget):
    def __init__(self, channel, alarm_name,
                 contact="NO", group="G1", parent=None):
        super().__init__(parent)
        self.channel    = channel
        self.alarm_name = alarm_name
        self.contact    = contact
        self.group      = group
        self.state      = "idle"
        self.blink_on   = True
        self.setFixedSize(245, 80)
        self.timer = QTimer()
        self.timer.timeout.connect(self._blink)

    def _blink(self):
        self.blink_on = not self.blink_on
        self.update()

    def set_alarm(self):
        self.state    = "alarm"
        self.blink_on = True
        self.timer.start(500)
        self.update()

    def set_normal(self):
        self.state = "normal"
        self.timer.stop()
        self.update()

    def set_idle(self):
        self.state    = "idle"
        self.blink_on = True
        self.timer.stop()
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QBrush(QColor("#0F1B33")))
        p.setPen(QPen(QColor("#3A4A6B"), 1))
        p.drawRect(0, 0, self.width()-1, self.height()-1)
        p.setPen(QPen(QColor("#FFFFFF"), 1))
        p.drawLine(1, 1, self.width()-2, 1)
        p.drawLine(1, 1, 1, self.height()-2)
        p.setPen(QPen(QColor("#2A3A5B"), 1))
        p.drawLine(self.width()-2, 1,
                   self.width()-2, self.height()-2)
        p.drawLine(1, self.height()-2,
                   self.width()-2, self.height()-2)

        # Channel badge
        p.setBrush(QBrush(QColor("#E94560")))
        p.setPen(Qt.NoPen)
        p.drawRect(4, 4, 28, 16)
        p.setPen(QColor("white"))
        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        p.drawText(QRect(4, 4, 28, 16),
                   Qt.AlignCenter, f"CH{self.channel}")

        # Group badge
        grp_bg = (QColor("#1D9E75") if self.group == "G1"
                  else QColor("#F6C90E"))
        p.setBrush(QBrush(grp_bg))
        p.setPen(Qt.NoPen)
        p.drawRect(35, 4, 24, 16)
        p.setPen(QColor("white"))
        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        p.drawText(QRect(35, 4, 24, 16),
                   Qt.AlignCenter, self.group)

        # NO/NC badge
        nc_bg = (QColor("#E94560") if self.contact == "NC"
                 else QColor("#378ADD"))
        p.setBrush(QBrush(nc_bg))
        p.setPen(Qt.NoPen)
        p.drawRect(62, 4, 24, 16)
        p.setPen(QColor("white"))
        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        p.drawText(QRect(62, 4, 24, 16),
                   Qt.AlignCenter, self.contact)

        # LED
        cx, cy, r = 20, 52, 14
        if self.state == "alarm" and self.blink_on:
            outer = QRadialGradient(cx, cy, r*2.5)
            outer.setColorAt(0, QColor(255, 0, 0, 160))
            outer.setColorAt(1, QColor(255, 0, 0, 0))
            p.setBrush(QBrush(outer))
            p.setPen(Qt.NoPen)
            p.drawEllipse(cx-r*2, cy-r*2, r*4, r*4)
            grad = QRadialGradient(cx-4, cy-4, r)
            grad.setColorAt(0, QColor(255, 180, 180))
            grad.setColorAt(0.4, QColor(255, 30, 30))
            grad.setColorAt(1, QColor(160, 0, 0))
            p.setBrush(QBrush(grad))
            p.setPen(QPen(QColor(200, 0, 0), 1))
            p.drawEllipse(cx-r, cy-r, r*2, r*2)
            led_text = "● FAULT"
            led_col  = QColor("#FF4444")
        elif self.state == "normal":
            grad = QRadialGradient(cx-3, cy-3, r)
            grad.setColorAt(0, QColor(100, 200, 100))
            grad.setColorAt(1, QColor(0, 100, 0))
            p.setBrush(QBrush(grad))
            p.setPen(QPen(QColor(0, 130, 0), 1))
            p.drawEllipse(cx-r, cy-r, r*2, r*2)
            led_text = "● NORMAL"
            led_col  = QColor("#1D9E75")
        else:
            p.setBrush(QBrush(QColor("#3A4A6B")))
            p.setPen(QPen(QColor("#4A5A7B"), 1))
            p.drawEllipse(cx-r, cy-r, r*2, r*2)
            led_text = "● IDLE"
            led_col  = QColor("#6B7BA0")

        # Alarm name
        p.setPen(QColor("#E8EAF0"))
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.drawText(QRect(40, 26, 200, 28),
                   Qt.AlignVCenter | Qt.TextWordWrap,
                   self.alarm_name)

        # Status text
        p.setPen(led_col)
        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        p.drawText(QRect(40, 56, 200, 18),
                   Qt.AlignVCenter, led_text)


# ─────────────────────────────────────────────────────────────
# MAIN GIC PANEL
# ─────────────────────────────────────────────────────────────
class GICPanel(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(
            "Alarm Annunciator — GIC Pune  |  "
            "Digital Assurance Testing System  v2.0")
        self.setGeometry(40, 40, 1060, 900)
        self.setStyleSheet("""
            QMainWindow{background-color:#0F1B33;}
            QWidget{background-color:#0F1B33;
                font-family:Segoe UI,Arial;
                font-size:11px;color:#E8EAF0;}
            QMenuBar{background-color:#0F1B33;
                border-bottom:1px solid #2A3A5B;}
            QMenuBar::item:selected{
                background:#7B2FF7;color:white;}
            QMenu{background:#0F1B33;
                border:1px solid #3A4A6B;}
            QMenu::item:selected{
                background:#7B2FF7;color:white;}
            QGroupBox{border:2px groove #3A4A6B;
                margin-top:12px;font-weight:bold;}
            QGroupBox::title{
                subcontrol-origin:margin;
                left:8px;top:2px;}
            QTextEdit{background:#0D1B2A;
                border:2px inset #3A4A6B;}
            QProgressBar{border:2px inset #3A4A6B;
                background:#0D1B2A;text-align:center;}
            QProgressBar::chunk{background:#7B2FF7;}
            QStatusBar{background:#0F1B33;
                border-top:1px solid #2A3A5B;}
        """)

        init_db()
        self.alarms        = list(SENSOR_DATA.keys())
        self.test_results  = []
        self.ai_summary    = ""
        self.ai_test_cases = []
        self.hooter_muted  = False
        self.alarms_acked  = False
        self.connected     = False
        self.contact_types = {
            a: SENSOR_DATA[a]["default_contact"]
            for a in self.alarms}
        self.groups = {
            a: SENSOR_DATA[a]["default_group"]
            for a in self.alarms}

        self.sound = SoundManager()

        self._build_menu()
        self._build_ui()
        self._build_statusbar()

    # ── Menu ──────────────────────────────────────
    def _build_menu(self):
        mb = self.menuBar()

        fm = mb.addMenu("File")
        fm.addAction("New Test Session",  self.reset_all)
        fm.addAction("Export Results...", self.generate_pdf)
        fm.addSeparator()
        fm.addAction("Exit", self.close)

        sm = mb.addMenu("Settings")
        sm.addAction("Communication Parameters",
                     self._show_comm_settings)
        sm.addAction("Production Mode",
                     self._show_prod_mode)
        sm.addSeparator()
        sm.addAction("Configure Channels",
                     self._show_channel_config)

        snd = mb.addMenu("Sound")
        snd.addAction("Mute All",
                      lambda: self._set_sound(False))
        snd.addAction("Unmute",
                      lambda: self._set_sound(True))
        snd.addAction("Test Sound",
                      lambda: self.sound.play_test_sweep())

        hm = mb.addMenu("Help")
        hm.addAction("About",       self._show_about)
        hm.addAction("GIC Support", self._show_support)

    # ── Status bar ────────────────────────────────
    def _build_statusbar(self):
        sb = self.statusBar()
        self.st_conn  = QLabel("  ⬤ DISCONNECTED  ")
        self.st_conn.setStyleSheet(
            "color:#FF4444;font-weight:bold;")
        self.st_did   = QLabel("  Device ID: 1  ")
        self.st_baud  = QLabel("  Baud: 9600  ")
        self.st_proto = QLabel("  RS485 Modbus  ")
        self.st_seq   = QLabel("  Sequence: A-4  ")
        self.st_snd   = QLabel("  🔊 Sound: ON  ")
        self.st_snd.setStyleSheet(
            "color:#1D9E75;font-weight:bold;")
        for w in [self.st_conn, self.st_did,
                  self.st_baud, self.st_proto,
                  self.st_seq, self.st_snd]:
            sb.addPermanentWidget(w)
        sb.showMessage("Ready")

    # ── UI ────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(6)
        root.setContentsMargins(8, 6, 8, 6)

        # Header
        hdr = QFrame()
        hdr.setFixedHeight(56)
        hdr.setStyleSheet("""QFrame{
            background:qlineargradient(
                x1:0,y1:0,x2:0,y2:1,
                stop:0 #1C3A8A,stop:1 #0A1F5C);
            border:1px solid #0A1F5C;}""")
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(12, 4, 12, 4)
        logo = QLabel("GIC")
        logo.setStyleSheet(
            "color:#F6C90E;font-size:22px;"
            "font-weight:bold;font-family:Segoe UI;"
            "letter-spacing:4px;")
        ttl = QLabel(
            "  Alarm Annunciator  —  "
            "Digital Assurance Testing System")
        ttl.setStyleSheet(
            "color:white;font-size:13px;"
            "font-weight:bold;font-family:Segoe UI;")
        ver = QLabel("v2.0")
        ver.setStyleSheet(
            "color:#F6C90E;font-size:11px;")
        self.snd_btn = QPushButton("🔊 Sound ON")
        self.snd_btn.setFixedSize(100, 28)
        self.snd_btn.setStyleSheet(
            "QPushButton{background:#1D9E75;color:white;"
            "border:1px solid #004400;font-weight:bold;"
            "font-size:10px;border-radius:3px;}"
            "QPushButton:hover{background:#1FB87E;}")
        self.snd_btn.clicked.connect(
            self._toggle_sound_btn)
        hl.addWidget(logo)
        hl.addWidget(ttl)
        hl.addStretch()
        hl.addWidget(self.snd_btn)
        hl.addWidget(ver)
        root.addWidget(hdr)

        # Connection bar
        cg = QGroupBox("Connection")
        cg.setFixedHeight(62)
        cl = QHBoxLayout(cg)
        cl.setContentsMargins(8, 4, 8, 4)
        cl.setSpacing(8)
        cl.addWidget(QLabel("Connection Mode:"))
        self.conn_mode = QComboBox()
        self.conn_mode.addItems(["Serial", "TCP/IP"])
        self.conn_mode.setFixedWidth(80)
        self.conn_mode.setStyleSheet(
            "border:2px inset #3A4A6B;background:#0D1B2A;")
        cl.addWidget(self.conn_mode)
        cl.addWidget(QLabel("Device ID:"))
        self.dev_id = QSpinBox()
        self.dev_id.setRange(1, 247)
        self.dev_id.setValue(1)
        self.dev_id.setFixedWidth(55)
        self.dev_id.setStyleSheet(
            "border:2px inset #3A4A6B;background:#0D1B2A;")
        cl.addWidget(self.dev_id)
        cl.addWidget(QLabel("Port:"))
        self.port_box = QComboBox()
        self.port_box.addItems(
            ["COM8", "COM9", "COM3", "COM4", "COM10"])
        self.port_box.setFixedWidth(70)
        self.port_box.setStyleSheet(
            "border:2px inset #3A4A6B;background:#0D1B2A;")
        cl.addWidget(self.port_box)
        cl.addWidget(QLabel("Baud:"))
        self.baud_box = QComboBox()
        self.baud_box.addItems(["9600", "19200", "38400"])
        self.baud_box.setFixedWidth(65)
        self.baud_box.setStyleSheet(
            "border:2px inset #3A4A6B;background:#0D1B2A;")
        cl.addWidget(self.baud_box)
        self.conn_btn = QPushButton("  Connect  ")
        self.conn_btn.setFixedHeight(26)
        self.conn_btn.setStyleSheet(
            self._xp_btn("#7B2FF7"))
        self.conn_btn.clicked.connect(
            self._toggle_connect)
        cl.addWidget(self.conn_btn)
        self.conn_st = QLabel("● Not Connected")
        self.conn_st.setStyleSheet(
            "color:#FF4444;font-weight:bold;")
        cl.addWidget(self.conn_st)
        cl.addStretch()
        self.prod_lbl = QLabel("  [SIMULATION MODE]  ")
        self.prod_lbl.setStyleSheet(
            "background:#F6C90E;color:#E8EAF0;"
            "font-weight:bold;padding:2px 6px;"
            "border:1px solid #CC9900;")
        cl.addWidget(self.prod_lbl)
        root.addWidget(cg)

        # AI test case box
        ag = QGroupBox(
            "🤖  AI Generated Test Cases  "
            "(Gemini 1.5 Flash)")
        ag.setFixedHeight(82)
        al = QVBoxLayout(ag)
        al.setContentsMargins(4, 4, 4, 4)
        self.ai_case_box = QTextEdit()
        self.ai_case_box.setReadOnly(True)
        self.ai_case_box.setStyleSheet(
            "background:#0D1B2A;"
            "border:2px inset #3A4A6B;"
            "font-size:10px;font-family:Courier New;"
            "color:#C9D6E8;")
        self.ai_case_box.setText(
            "Click 'Generate AI Tests' to simulate "
            "GIC sensor readings...")
        al.addWidget(self.ai_case_box)
        root.addWidget(ag)

        # 8 channel panel
        chg = QGroupBox(
            "Virtual 8-Channel Annunciator Panel  "
            "[ CH=Channel | G1/G2=Group | "
            "NO/NC=Contact Type ]")
        cgl = QGridLayout(chg)
        cgl.setSpacing(6)
        cgl.setContentsMargins(6, 14, 6, 6)
        self.led_widgets = {}
        for i, alarm in enumerate(self.alarms):
            w = ChannelWidget(
                i+1, alarm,
                self.contact_types[alarm],
                self.groups[alarm])
            self.led_widgets[alarm] = w
            cgl.addWidget(w, i//4, i%4)
        root.addWidget(chg)

        # Bottom row
        bot = QHBoxLayout()
        bot.setSpacing(8)

        # Jig controls
        jg = QGroupBox("Jig Controls  (JAAR-FUN18-02)")
        jg.setFixedWidth(380)
        jl = QVBoxLayout(jg)
        jl.setContentsMargins(8, 14, 8, 8)
        jl.setSpacing(6)
        jr = QHBoxLayout()
        for lbl, slot, tip in [
            ("TEST", self.jig_test,
             "Test all channels"),
            ("MUT",  self.jig_mute,
             "Mute hooter"),
            ("ACK",  self.jig_ack,
             "Acknowledge alarms"),
            ("RST",  self.jig_rst,
             "Reset all"),
        ]:
            b = QPushButton(lbl)
            b.setFixedSize(72, 28)
            b.setToolTip(tip)
            b.setStyleSheet(self._xp_btn("#5C5C5C"))
            b.clicked.connect(slot)
            jr.addWidget(b)
        jl.addLayout(jr)

        ir = QHBoxLayout()
        self.mut_label = QLabel("🔊 HOOTER: ACTIVE")
        self.mut_label.setAlignment(Qt.AlignCenter)
        self.mut_label.setFixedHeight(24)
        self.mut_label.setStyleSheet(
            "background:#3A1B26;color:#FF4444;"
            "border:1px solid #FF4444;"
            "font-weight:bold;font-size:10px;padding:2px;")
        self.ack_label = QLabel("ALARMS: UNACKED")
        self.ack_label.setAlignment(Qt.AlignCenter)
        self.ack_label.setFixedHeight(24)
        self.ack_label.setStyleSheet(
            "background:#332B0F;color:#F6C90E;"
            "border:1px solid #CC9900;"
            "font-weight:bold;font-size:10px;padding:2px;")
        ir.addWidget(self.mut_label)
        ir.addWidget(self.ack_label)
        jl.addLayout(ir)

        sq = QLabel(
            "Alarm Sequence: A-4  |  "
            "Auto Reset  |  No Lock-in")
        sq.setAlignment(Qt.AlignCenter)
        sq.setStyleSheet(
            "background:#16332A;color:#1D9E75;"
            "border:1px solid #1D9E75;"
            "font-weight:bold;font-size:10px;padding:3px;")
        jl.addWidget(sq)
        bot.addWidget(jg)

        # Relay outputs
        rg = QGroupBox("Relay Output Status")
        rl = QGridLayout(rg)
        rl.setContentsMargins(8, 14, 8, 8)
        rl.setSpacing(6)
        self.relay_g1   = RelayLED(
            "GROUP-1 RELAY\nNO & NC Output")
        self.relay_g2   = RelayLED(
            "GROUP-2 RELAY\nNO & NC Output")
        self.relay_rb   = RelayLED(
            "RING BACK RELAY\nNO & NC Output")
        self.relay_hoot = RelayLED(
            "HOOTER RELAY\nNO & NC Output")
        rl.addWidget(self.relay_g1,   0, 0)
        rl.addWidget(self.relay_g2,   0, 1)
        rl.addWidget(self.relay_rb,   1, 0)
        rl.addWidget(self.relay_hoot, 1, 1)
        bot.addWidget(rg)

        # AI analysis
        arg = QGroupBox(
            "AI Analysis  —  GIC Engineer Report")
        arl = QVBoxLayout(arg)
        arl.setContentsMargins(4, 14, 4, 4)
        self.ai_box = QTextEdit()
        self.ai_box.setReadOnly(True)
        self.ai_box.setStyleSheet(
            "background:#0D1B2A;font-size:10px;"
            "font-family:Courier New;color:#C9D6E8;"
            "border:2px inset #3A4A6B;")
        self.ai_box.setText(
            "AI report appears after tests run...")
        arl.addWidget(self.ai_box)
        bot.addWidget(arg)
        root.addLayout(bot)

        # Action buttons
        abg = QGroupBox()
        abg.setFixedHeight(52)
        abl = QHBoxLayout(abg)
        abl.setContentsMargins(6, 6, 6, 6)
        abl.setSpacing(8)
        for lbl, col, slot in [
            ("🤖  Generate AI Tests",
             "#1C3A8A", self.generate_ai_tests),
            ("▶  Run All Tests",
             "#1D9E75", self.run_all_tests),
            ("🔄  Reset",
             "#8B0000", self.reset_all),
            ("📄  Export PDF Report",
             "#5C5C00", self.generate_pdf),
        ]:
            b = QPushButton(lbl)
            b.setFixedHeight(34)
            b.setStyleSheet(self._xp_btn(col))
            b.clicked.connect(slot)
            abl.addWidget(b)
        root.addWidget(abg)

        # Progress
        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setFixedHeight(18)
        root.addWidget(self.progress)

        # Log
        lg = QGroupBox("Test Results Log")
        lg.setFixedHeight(90)
        ll = QVBoxLayout(lg)
        ll.setContentsMargins(4, 10, 4, 4)
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setStyleSheet(
            "background:#0D1B2A;font-size:10px;"
            "font-family:Courier New;color:#4ECCA3;"
            "border:2px inset #3A4A6B;")
        self.log_box.setText(
            "GIC Annunciator System Ready.\n")
        ll.addWidget(self.log_box)
        root.addWidget(lg)

    # ── Helper ────────────────────────────────────
    def _xp_btn(self, bg):
        return f"""
            QPushButton{{
                background:qlineargradient(
                    x1:0,y1:0,x2:0,y2:1,
                    stop:0 #FFFFFF,
                    stop:0.5 {bg},
                    stop:1 #000000);
                color:white;font-weight:bold;
                border:2px outset #3A4A6B;
                font-family:Segoe UI;font-size:11px;
                padding:2px 8px;}}
            QPushButton:hover{{
                border:2px outset #7B2FF7;}}
            QPushButton:pressed{{
                border:2px inset #3A4A6B;}}"""

    def _set_sound(self, on):
        if on:
            self.sound.unmute()
            self.snd_btn.setText("🔊 Sound ON")
            self.snd_btn.setStyleSheet(
                "QPushButton{background:#1D9E75;"
                "color:white;border:1px solid #004400;"
                "font-weight:bold;font-size:10px;"
                "border-radius:3px;}"
                "QPushButton:hover{background:#1FB87E;}")
            self.st_snd.setText("  🔊 Sound: ON  ")
            self.st_snd.setStyleSheet(
                "color:#1D9E75;font-weight:bold;")
        else:
            self.sound.mute()
            self.snd_btn.setText("🔇 Sound OFF")
            self.snd_btn.setStyleSheet(
                "QPushButton{background:#FF4444;"
                "color:white;border:1px solid #7A1A1A;"
                "font-weight:bold;font-size:10px;"
                "border-radius:3px;}"
                "QPushButton:hover{background:#FF3030;}")
            self.st_snd.setText("  🔇 Sound: OFF  ")
            self.st_snd.setStyleSheet(
                "color:#FF4444;font-weight:bold;")

    def _toggle_sound_btn(self):
        self._set_sound(self.sound.muted)

    # ── Connection ────────────────────────────────
    def _toggle_connect(self):
        if not self.connected:
            self.connected = True
            self.conn_btn.setText("  Disconnect  ")
            self.conn_st.setText("● Connected")
            self.conn_st.setStyleSheet(
                "color:#1D9E75;font-weight:bold;")
            self.st_conn.setText("  ⬤ CONNECTED  ")
            self.st_conn.setStyleSheet(
                "color:#1D9E75;font-weight:bold;")
            port = self.port_box.currentText()
            baud = self.baud_box.currentText()
            did  = self.dev_id.value()
            self.log_box.append(
                f"✅ Connected: {port} | Baud:{baud} | "
                f"Device ID:{did} | RS485 Modbus\n")
            self.statusBar().showMessage(
                f"Connected to {port} at {baud} baud")
            self.sound.play("connect")
        else:
            self.connected = False
            self.conn_btn.setText("  Connect  ")
            self.conn_st.setText("● Not Connected")
            self.conn_st.setStyleSheet(
                "color:#FF4444;font-weight:bold;")
            self.st_conn.setText("  ⬤ DISCONNECTED  ")
            self.st_conn.setStyleSheet(
                "color:#FF4444;font-weight:bold;")
            self.log_box.append("🔌 Disconnected\n")
            self.statusBar().showMessage("Disconnected")

    # ── Dialogs ───────────────────────────────────
    def _show_comm_settings(self):
        d = QDialog(self)
        d.setWindowTitle("Communication Parameters")
        d.setFixedSize(320, 220)
        d.setStyleSheet(
            "background:#0F1B33;font-family:Segoe UI;")
        lay = QFormLayout(d)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(10)
        for lbl, items, default in [
            ("Baud Rate:",
             ["9600","19200","38400","115200"], "9600"),
            ("Parity:",
             ["None","Even","Odd"], "None"),
            ("Stop Bits:",
             ["1","2"], "1"),
        ]:
            cb = QComboBox()
            cb.addItems(items)
            cb.setCurrentText(default)
            cb.setStyleSheet(
                "border:2px inset #3A4A6B;background:#0D1B2A;")
            lay.addRow(lbl, cb)
        sp = QSpinBox()
        sp.setRange(1, 247)
        sp.setValue(1)
        sp.setStyleSheet(
            "border:2px inset #3A4A6B;background:#0D1B2A;")
        lay.addRow("Device ID:", sp)
        note = QLabel(
            "Default: 9600 / None / 1 Stop / ID=1\n"
            "(GIC 4801CON001)")
        note.setStyleSheet("color:#8896B5;font-size:10px;")
        lay.addRow(note)
        ok = QPushButton("OK")
        ok.setStyleSheet(self._xp_btn("#7B2FF7"))
        ok.setFixedHeight(26)
        ok.clicked.connect(d.accept)
        lay.addRow(ok)
        d.exec_()

    def _show_prod_mode(self):
        d = QDialog(self)
        d.setWindowTitle("Production Mode")
        d.setFixedSize(280, 160)
        d.setStyleSheet(
            "background:#0F1B33;font-family:Segoe UI;")
        lay = QVBoxLayout(d)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.addWidget(
            QLabel("Enter Production Mode Password:"))
        pw = QLineEdit()
        pw.setEchoMode(QLineEdit.Password)
        pw.setStyleSheet(
            "border:2px inset #3A4A6B;"
            "background:#0D1B2A;padding:3px;")
        lay.addWidget(pw)
        ok = QPushButton("OK")
        ok.setStyleSheet(self._xp_btn("#7B2FF7"))
        ok.setFixedHeight(26)

        def check():
            if pw.text() == "8888":
                self.prod_lbl.setText(
                    "  [PRODUCTION MODE]  ")
                self.prod_lbl.setStyleSheet(
                    "background:#1D9E75;color:white;"
                    "font-weight:bold;padding:2px 6px;"
                    "border:1px solid #004400;")
                self.log_box.append(
                    "✅ Production Mode activated"
                    " (Password: 8888)\n")
                self.sound.play("connect")
                d.accept()
            else:
                QMessageBox.warning(
                    d, "Wrong Password",
                    "Incorrect. Default: 8888")

        ok.clicked.connect(check)
        lay.addWidget(ok)
        d.exec_()

    def _show_channel_config(self):
        d = QDialog(self)
        d.setWindowTitle("Configure Channels")
        d.setFixedSize(500, 400)
        d.setStyleSheet(
            "background:#0F1B33;font-family:Segoe UI;")
        lay = QVBoxLayout(d)
        lay.addWidget(QLabel(
            "Configure NO/NC and Group per channel:"))
        tbl = QTableWidget(8, 4)
        tbl.setHorizontalHeaderLabels(
            ["Ch", "Alarm", "Contact", "Group"])
        tbl.setStyleSheet(
            "background:#0D1B2A;border:2px inset #3A4A6B;")
        tbl.setColumnWidth(0, 50)
        tbl.setColumnWidth(1, 160)
        tbl.setColumnWidth(2, 70)
        tbl.setColumnWidth(3, 70)
        self.cfg = []
        for i, a in enumerate(self.alarms):
            tbl.setItem(i, 0, QTableWidgetItem(f"CH{i+1}"))
            tbl.setItem(i, 1, QTableWidgetItem(a))
            cb = QComboBox()
            cb.addItems(["NO", "NC"])
            cb.setCurrentText(self.contact_types[a])
            gb = QComboBox()
            gb.addItems(["G1", "G2"])
            gb.setCurrentText(self.groups[a])
            tbl.setCellWidget(i, 2, cb)
            tbl.setCellWidget(i, 3, gb)
            self.cfg.append((a, cb, gb))
        lay.addWidget(tbl)

        def apply():
            for a, cb, gb in self.cfg:
                self.contact_types[a] = cb.currentText()
                self.groups[a]        = gb.currentText()
                self.led_widgets[a].contact = \
                    cb.currentText()
                self.led_widgets[a].group   = \
                    gb.currentText()
                self.led_widgets[a].update()
            self.log_box.append(
                "⚙️ Channel config updated\n")
            d.accept()

        ok = QPushButton("Apply")
        ok.setStyleSheet(self._xp_btn("#7B2FF7"))
        ok.setFixedHeight(28)
        ok.clicked.connect(apply)
        lay.addWidget(ok)
        d.exec_()

    def _show_about(self):
        QMessageBox.about(self, "About",
            "GIC Pune — Digital Assurance\n"
            "Automated Testing for Next-Gen "
            "Annunciator Products\n\n"
            "Version: 2.0\n"
            "Protocol: RS485 Modbus\n"
            "Baud Rate: 9600\n"
            "Device ID: 1\n"
            "Doc Ref: 4801CON001\n\n"
            "AI: Google Gemini 1.5 Flash\n"
            "Platform: Python + PyQt5")

    def _show_support(self):
        QMessageBox.information(self, "GIC Support",
            "General Industrial Controls Pvt. Ltd.\n"
            "Pune, Maharashtra, India\n\n"
            "Process Sheet: 4801CON001\n"
            "Jig: JAAR-FUN18-02\n"
            "Standard: ISA-18.1 / IEC 62682")

    # ── Jig Buttons ───────────────────────────────
    def jig_test(self):
        self.log_box.append(
            "🔬 JIG TEST: Cycling all channels...\n")
        self.statusBar().showMessage("JIG TEST running...")
        self.sound.play_test_sweep()
        for alarm in self.alarms:
            self.led_widgets[alarm].set_alarm()
            QApplication.processEvents()
            QThread.msleep(250)
        QThread.msleep(400)
        for alarm in self.alarms:
            self.led_widgets[alarm].set_idle()
            QApplication.processEvents()
            QThread.msleep(150)
        self.log_box.append(
            "✅ JIG TEST complete — 8 channels OK\n")
        self.statusBar().showMessage("JIG TEST complete")

    def jig_mute(self):
        self.hooter_muted = not self.hooter_muted
        if self.hooter_muted:
            self.relay_hoot.set_off()
            self.mut_label.setText("🔇 HOOTER: MUTED")
            self.mut_label.setStyleSheet(
                "background:#16332A;color:#1D9E75;"
                "border:1px solid #1D9E75;"
                "font-weight:bold;font-size:10px;"
                "padding:2px;")
            self.sound.mute()
            self.st_snd.setText("  🔇 Sound: MUTED  ")
            self.st_snd.setStyleSheet(
                "color:#FF4444;font-weight:bold;")
            self.log_box.append(
                "🔇 MUT: Hooter muted — "
                "alarm sound stopped\n")
        else:
            self.mut_label.setText("🔊 HOOTER: ACTIVE")
            self.mut_label.setStyleSheet(
                "background:#3A1B26;color:#FF4444;"
                "border:1px solid #FF4444;"
                "font-weight:bold;font-size:10px;"
                "padding:2px;")
            self.sound.unmute()
            self.st_snd.setText("  🔊 Sound: ON  ")
            self.st_snd.setStyleSheet(
                "color:#1D9E75;font-weight:bold;")
            self.log_box.append(
                "🔊 MUT: Hooter re-activated\n")

    def jig_ack(self):
        self.alarms_acked = True
        self.ack_label.setText("ALARMS: ACKNOWLEDGED ✅")
        self.ack_label.setStyleSheet(
            "background:#16332A;color:#1D9E75;"
            "border:1px solid #1D9E75;"
            "font-weight:bold;font-size:10px;"
            "padding:2px;")
        self.sound.stop_alarm()
        self.sound.play_ack()
        self.log_box.append(
            "✅ ACK: Alarms acknowledged — "
            "A-4: Auto Reset armed\n")
        self.statusBar().showMessage(
            "Alarms acknowledged — press RST to complete")

    def jig_rst(self):
        self.sound.stop_alarm()
        self.sound.play_all_clear()
        self.reset_all()
        self.log_box.append(
            "🔁 RST: A-4 sequence complete — "
            "Auto Reset executed\n")

    # ── Relay Outputs ─────────────────────────────
    def _update_relays(self, fault_channels):
        g1 = [a for a in fault_channels
              if self.groups[a] == "G1"]
        g2 = [a for a in fault_channels
              if self.groups[a] == "G2"]
        if g1:
            self.relay_g1.set_active()
            self.log_box.append(
                f"   ⚡ RELAY G1 ON — {', '.join(g1)}")
        else:
            self.relay_g1.set_off()
        if g2:
            self.relay_g2.set_active()
            self.log_box.append(
                f"   ⚡ RELAY G2 ON — {', '.join(g2)}")
        else:
            self.relay_g2.set_off()
        if fault_channels:
            self.relay_rb.set_active()
            if not self.hooter_muted:
                self.relay_hoot.set_active()
                self.log_box.append(
                    "   🚨 RING BACK + HOOTER RELAY ON\n")
            else:
                self.log_box.append(
                    "   🔇 RING BACK ON | HOOTER: Muted\n")
        else:
            self.relay_rb.set_off()
            self.relay_hoot.set_off()

    # ── AI Test Generation ────────────────────────
    def generate_ai_tests(self):
        self.statusBar().showMessage(
            "AI generating test cases...")
        self.ai_case_box.setText(
            "🤖 Gemini AI analyzing GIC sensor "
            "conditions...")
        QApplication.processEvents()
        decisions = generate_ai_test_cases(SENSOR_DATA)
        lines = []
        self.ai_test_cases = []
        for i, (alarm, data) in enumerate(
                SENSOR_DATA.items()):
            is_f    = decisions[i]
            contact = self.contact_types[alarm]
            group   = self.groups[alarm]
            if is_f:
                v = random.randint(
                    data["fault_min"], data["fault_max"])
                r = random.choice(data["fault_reasons"])
                s = "FAULT"
            else:
                v = random.randint(
                    data["normal_min"], data["normal_max"])
                r = random.choice(data["normal_reasons"])
                s = "NORMAL"
            self.ai_test_cases.append({
                "channel": i+1, "alarm": alarm,
                "is_faulty": is_f, "value": v,
                "unit": data["unit"], "reason": r,
                "range": data["normal_range"],
                "contact": contact, "group": group,
            })
            lines.append(
                f"CH{i+1} [{s}] {alarm}: "
                f"{v} {data['unit']} "
                f"(ok:{data['normal_range']}) "
                f"[{contact}][{group}] — {r}")
        self.ai_case_box.setText("\n".join(lines))
        self.statusBar().showMessage(
            "AI test cases ready — click Run All Tests")
        self.sound.play("normal")
        self.log_box.append(
            "🤖 AI generated 8 test cases\n")

    # ── Run All Tests ─────────────────────────────
    def run_all_tests(self):
        if not self.ai_test_cases:
            QMessageBox.warning(self, "No Tests",
                "Click Generate AI Tests first!")
            return
        self.test_results = []
        self.alarms_acked = False
        self.ack_label.setText("ALARMS: UNACKED")
        self.ack_label.setStyleSheet(
            "background:#332B0F;color:#F6C90E;"
            "border:1px solid #CC9900;"
            "font-weight:bold;font-size:10px;padding:2px;")
        self.log_box.clear()
        self.progress.setValue(0)
        self.ai_box.setText("Running tests...")
        self.log_box.append(
            "=== GIC Annunciator Automated Test Run ===\n"
            "Sequence: A-4 | Auto Reset | No Lock-in\n"
            f"Device ID:{self.dev_id.value()} | "
            f"Port:{self.port_box.currentText()} | "
            f"Baud:{self.baud_box.currentText()}\n")
        clear_results()
        self.relay_g1.set_off()
        self.relay_g2.set_off()
        self.relay_rb.set_off()
        self.relay_hoot.set_off()
        self.sound.stop_alarm()
        for alarm in self.alarms:
            self.led_widgets[alarm].set_idle()
        QApplication.processEvents()

        led_status     = {}
        fault_channels = []
        total = len(self.ai_test_cases)

        for i, test in enumerate(self.ai_test_cases):
            alarm   = test["alarm"]
            is_f    = test["is_faulty"]
            v       = test["value"]
            unit    = test["unit"]
            reason  = test["reason"]
            rng     = test["range"]
            ch      = test["channel"]
            contact = test["contact"]
            group   = test["group"]

            self.statusBar().showMessage(
                f"Testing CH{ch}: {alarm} "
                f"[{contact}][{group}]")
            self.log_box.append(
                f"CH{ch} [{contact}][{group}] "
                f"{alarm}: {v} {unit} (normal:{rng})")
            QApplication.processEvents()
            QThread.msleep(750)

            if is_f:
                self.led_widgets[alarm].set_alarm()
                if not self.sound.alarm_playing:
                    self.sound.play_alarm_loop()
                self.log_box.append(
                    f"  >> FAULT | Relay {group} | "
                    f"Contact {contact} triggered 🚨")
                led_status[alarm] = "ALARM"
                fault_channels.append(alarm)
                result = "FAIL"
            else:
                self.led_widgets[alarm].set_normal()
                self.sound.play("normal")
                self.log_box.append(
                    "  >> NORMAL | No relay activation ✅")
                led_status[alarm] = "NORMAL"
                result = "PASS"

            save_result(
                ch, alarm, f"{v} {unit}", rng,
                "NORMAL", f"{v} {unit}", result)
            self.test_results.append({
                "alarm":   alarm,
                "result":  result,
                "value":   f"{v} {unit}",
                "reason":  reason,
                "contact": contact,
                "group":   group,
            })
            self.progress.setValue(
                int(((i+1)/total)*100))
            QApplication.processEvents()

        self._update_relays(fault_channels)
        with open(STATUS_FILE, "w") as f:
            json.dump(led_status, f, indent=2)

        faults = sum(1 for r in self.test_results
                     if r["result"] == "FAIL")
        normal = total - faults
        self.log_box.append(
            f"\n=== RESULT: {faults} FAULTS | "
            f"{normal} NORMAL | {total} TOTAL ===")
        self.log_box.append(
            "A-4: Press ACK then RST "
            "to complete sequence\n")
        self.statusBar().showMessage(
            f"Done: {faults} faults, {normal} normal "
            f"— Press ACK then RST")
        self.ai_box.setText("🤖 Analyzing...")
        QApplication.processEvents()
        self.ai_summary = get_ai_analysis(self.test_results)
        self.ai_box.setText(self.ai_summary)

    # ── Reset ─────────────────────────────────────
    def reset_all(self):
        self.ai_test_cases = []
        self.test_results  = []
        self.hooter_muted  = False
        self.alarms_acked  = False
        for alarm in self.alarms:
            self.led_widgets[alarm].set_idle()
        self.relay_g1.set_off()
        self.relay_g2.set_off()
        self.relay_rb.set_off()
        self.relay_hoot.set_off()
        self.sound.stop_alarm()
        self.progress.setValue(0)
        self.log_box.setText(
            "System Reset — A-4 cleared.\n")
        self.ai_box.setText(
            "AI report appears after tests run...")
        self.ai_case_box.setText(
            "Click 'Generate AI Tests' to simulate "
            "GIC sensor readings...")
        self.mut_label.setText("🔊 HOOTER: ACTIVE")
        self.mut_label.setStyleSheet(
            "background:#3A1B26;color:#FF4444;"
            "border:1px solid #FF4444;"
            "font-weight:bold;font-size:10px;padding:2px;")
        self.ack_label.setText("ALARMS: UNACKED")
        self.ack_label.setStyleSheet(
            "background:#332B0F;color:#F6C90E;"
            "border:1px solid #CC9900;"
            "font-weight:bold;font-size:10px;padding:2px;")
        self.statusBar().showMessage("System reset")

    # ── PDF Report ────────────────────────────────
    def generate_pdf(self):
        if not self.test_results:
            QMessageBox.warning(self, "No Data",
                "Run tests first!")
            return
        self.log_box.append(
            "\nGenerating PDF report...")
        QApplication.processEvents()
        filename = generate_report(self.ai_summary)
        self.log_box.append(
            f"Report saved: {filename}\n")
        self.sound.play("connect")
        QMessageBox.information(
            self, "Export Complete",
            f"GIC Test Report saved:\n{filename}")


# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Windows")
    window = GICPanel()
    window.show()
    sys.exit(app.exec_())