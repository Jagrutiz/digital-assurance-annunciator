import threading
import time

try:
    import pygame
    import numpy as np
    pygame.mixer.pre_init(
        frequency=22050, size=-16, channels=2, buffer=256)
    pygame.mixer.init()
    pygame.init()
    SOUND_AVAILABLE = True
    print("✅ Sound system initialized")
except Exception as e:
    SOUND_AVAILABLE = False
    print(f"⚠️ Sound not available: {e}")


def make_tone(freq, duration, volume=0.7, shape="square"):
    if not SOUND_AVAILABLE:
        return None
    try:
        rate   = 22050
        frames = int(duration * rate)
        t      = np.linspace(0, duration, frames, False)

        if shape == "square":
            wave = np.sign(np.sin(2 * np.pi * freq * t))
        else:
            wave = np.sin(2 * np.pi * freq * t)

        # Fade to avoid clicks
        fade = int(rate * 0.01)
        if fade > 0 and len(wave) > fade * 2:
            wave[:fade]  *= np.linspace(0, 1, fade)
            wave[-fade:] *= np.linspace(1, 0, fade)

        wave = (wave * volume * 32767).astype(np.int16)

        # Make stereo — required for pygame
        stereo = np.column_stack([wave, wave])
        sound  = pygame.sndarray.make_sound(stereo)
        return sound
    except Exception as e:
        print(f"Tone error: {e}")
        return None


class SoundManager:
    def __init__(self):
        self.alarm_playing = False
        self.muted         = False
        self._stop_flag    = False
        self._thread       = None
        self._load()

    def _load(self):
        self.tones = {}
        if not SOUND_AVAILABLE:
            return
        try:
            self.tones["alarm"]   = make_tone(880, 0.25, 0.9, "square")
            self.tones["normal"]  = make_tone(440, 0.12, 0.3, "sine")
            self.tones["ack"]     = make_tone(660, 0.18, 0.6, "sine")
            self.tones["connect"] = make_tone(880, 0.10, 0.4, "sine")
            self.tones["t1"] = make_tone(330, 0.08, 0.4, "sine")
            self.tones["t2"] = make_tone(440, 0.08, 0.4, "sine")
            self.tones["t3"] = make_tone(550, 0.08, 0.4, "sine")
            self.tones["t4"] = make_tone(660, 0.08, 0.4, "sine")
            self.tones["t5"] = make_tone(770, 0.08, 0.4, "sine")
            self.tones["t6"] = make_tone(880, 0.08, 0.4, "sine")
            self.tones["c1"] = make_tone(660, 0.18, 0.4, "sine")
            self.tones["c2"] = make_tone(550, 0.18, 0.4, "sine")
            self.tones["c3"] = make_tone(440, 0.18, 0.4, "sine")
            print("✅ All tones loaded successfully")
        except Exception as e:
            print(f"Load error: {e}")

    def play(self, name):
        if self.muted or not SOUND_AVAILABLE:
            return
        try:
            if name in self.tones and self.tones[name]:
                self.tones[name].play()
        except Exception as e:
            print(f"Play error: {e}")

    def play_alarm_loop(self):
        if self.muted or not SOUND_AVAILABLE:
            return
        if self.alarm_playing:
            return
        self.alarm_playing = True
        self._stop_flag    = False

        def _loop():
            print("🔊 Alarm beeping started!")
            while not self._stop_flag and not self.muted:
                try:
                    if self.tones.get("alarm"):
                        self.tones["alarm"].play()
                    time.sleep(0.4)
                except Exception as e:
                    print(f"Loop error: {e}")
                    break
            self.alarm_playing = False
            print("🔇 Alarm beeping stopped")

        self._thread = threading.Thread(
            target=_loop, daemon=True)
        self._thread.start()

    def stop_alarm(self):
        self._stop_flag    = True
        self.alarm_playing = False
        if SOUND_AVAILABLE:
            try:
                pygame.mixer.stop()
            except:
                pass

    def mute(self):
        self.muted = True
        self.stop_alarm()
        print("🔇 All sounds muted")

    def unmute(self):
        self.muted = False
        print("🔊 Sounds unmuted")

    def play_ack(self):
        if self.muted or not SOUND_AVAILABLE:
            return
        def _go():
            self.play("ack")
            time.sleep(0.28)
            self.play("ack")
        threading.Thread(target=_go, daemon=True).start()

    def play_all_clear(self):
        if self.muted or not SOUND_AVAILABLE:
            return
        def _go():
            for k in ["c1", "c2", "c3"]:
                self.play(k)
                time.sleep(0.28)
        threading.Thread(target=_go, daemon=True).start()

    def play_test_sweep(self):
        if self.muted or not SOUND_AVAILABLE:
            return
        def _go():
            for k in ["t1","t2","t3","t4","t5","t6"]:
                self.play(k)
                time.sleep(0.12)
        threading.Thread(target=_go, daemon=True).start()