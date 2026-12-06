#!/usr/bin/env python3
"""
flow_ranger_recorder.py  --  Fliegen, aufzeichnen, nachfliegen
==============================================================
Version 3.3 vom 19.09.2026. Ältere Versionen stehen im Git-Verlauf.

Neu in 3.3: Der Kalman-Reset vor dem Start wird geprüft (wie im
Heimflug-Skript 2.3). Vorher setzt das Skript den Startpunkt
ausdrücklich auf x = y = 0, Richtung 0. Grund: Flug 19.09. 20:03
begann bei x -0,57 statt 0. Das Heimflug-Skript schreibt vor dem
Rückflug die Landestelle in die Drohne, und dieser Wert bleibt bis
zum Ausschalten drin. Ein bloßer Reset übernimmt ihn dann.

Start
-----
  py flow_ranger_recorder.py            normal, mit Akkuschutz
  py flow_ranger_recorder.py maxakku    ohne jede Akkuprüfung

Mit maxakku fliegt sie, bis der Akku sie nicht mehr trägt. Das Ende
kommt auf eine von zwei Arten:
  - Sie sackt auf den Boden und kommt nicht mehr hoch. Nach 3 s gehen
    die Motoren aus ("Akku am Ende").
  - Die Firmware schaltet die Drohne ab, wenn der Akku 5 s unter 3,0 V
    liegt (pm_stm32f4.c, pmSystemShutdown). Dann FÄLLT sie aus der
    aktuellen Höhe. Deshalb in diesem Modus tief fliegen.
Alle anderen Schutzfunktionen (Hindernisse, Decke, Tasten, Funk) bleiben.

Was neu ist gegenüber 3.1
-------------------------
Grundlage sind die Flüge vom 13. und 14.09.2026 (Ordner HEUTE und test).
 1. Möbel unter ihr: Die gemessene Höhe bezieht sich auf die Fläche
    direkt unter der Drohne. Im Flug 00:37 sprang sie von 1,25 auf 0,52 m,
    die Drohne stieg nach und stieß an die Decke (vermutlich ein Tisch
    oder Bett, noch nicht nachgeprüft). Jetzt gilt ein Sprung von mehr
    als 12 cm in 50 ms als Möbelkante und wird herausgerechnet.
    Grenze: Eine schräge Kante verteilt den Sprung auf mehrere Takte und
    wird nicht erkannt.
 2. Aktiver Deckenschutz: Ist oben weniger als 40 cm frei, sinkt sie,
    statt nur nicht weiter zu steigen.
 3. Steigen mit Vorlauf: Beim Steigen liegt das Ziel höchstens 15 cm über
    der gemessenen Höhe. In 3.1 hing sie beim Steigen bis 42 cm hinterher
    und schoss danach bis 49 cm über das Ziel (Flug 02:08: 1,79 m statt
    1,30 m, oben nur noch 0,55 m frei).
 4. Notlandung nur bei echten Messungen: Die Sensoren messen 10-mal pro
    Sekunde, das Log kommt 20-mal. Ein Messwert stand also in zwei Zeilen
    und zählte in 3.1 doppelt (Flug 01:16: Notlandung durch einen einzigen
    Wert 0,06 m rechts). Jetzt: zwei verschiedene Messungen unter 10 cm
    oder 0,12 s lang darunter, gemessen mit der Uhr der Drohne (so zählen
    auch zwei gleiche Messungen, und ein Funkloch zählt nicht).
 5. Abstandsfilter: Werte unter 3 cm zählen als "ganz nah", wenn vorher
    etwas nah war, sonst als Ausreißer. Eine ungültige Messung (auch "zu
    nah") meldet der Multi-Ranger als 32767 mm, genau wie "nichts gesehen"
    (Firmware multiranger.c). War vorher etwas unter 30 cm, wird deshalb
    der alte Wert bis zu 1 s gehalten, statt "frei" zu melden. Ob das in
    echt vorkommt, zeigt erst die CSV eines echten Fluges.
 6. Höhe verloren: Sackt sie unter 10 cm, obwohl sie höher soll (schwacher
    Akku, Flug 02:11), stoppt die Fahrt, damit sie nicht über den Boden
    rutscht.
 7. Replay mit Wegkorrektur: Die Aufnahme speichert jetzt auch Position
    und Richtung. Beim Nachfliegen wird die Abweichung sanft
    zurückgeregelt (höchstens 0,2 m/s und 30 Grad/s). Ohne Korrektur lag
    sie nach 65 s rund 1,5 m daneben (Flug 01:16). Ist der Weg mehr als
    1 m oder die Richtung mehr als 45 Grad daneben, schaltet sich die
    Korrektur ab. Alte Aufnahmen gehen weiter, dann ohne Korrektur.
 8. Hinweise am Boden: Vorne 0,20 m am Boden ist meist der Boden selbst.
    Nach dem Abheben werden die Abstände neu gemeldet.
 9. Zusammenfassung: Statt "Einbruch unter Last" (Ruhe minus tiefster
    Wert, war irreführend) steht dort der Einbruch beim Schweben in den
    ersten 2 s, zum Vergleich mit dem neuen Akku.
10. Gas messen (für den schwereren 350-mAh-Akku): Das zusätzliche Gewicht
    gleicht die Firmware selbst aus, das Skript sendet nur Höhe und
    Tempo. Es kostet aber Reserve zum Steigen. Deshalb werden jetzt die
    vier Motoren mitgeschrieben. Nach 2 s Schweben meldet das Skript das
    Schwebegas und warnt, wenn der stärkste Motor über 90 % liegt.
    Zum Vergleich der alte 250-mAh-Akku (22./23.08.2026): im Mittel
    68-71 %, stärkster Motor 74-81 %.

Aus Version 3.1 übernommen
--------------------------
 1. START hängt nicht mehr fest. Die alte Entprell-Schleife las den
    Controller nicht neu und lief endlos. Die Drohne bekam dann keine
    Befehle mehr, und die Firmware schaltete nach 2 s die Motoren ab.
 2. Der Schutz ist schon beim Abheben aktiv, nicht erst danach.
 3. Bremszone: Ab 50 cm wird die Fahrt auf ein Hindernis zu gedrosselt,
    bei 10 cm ist Schluss. 10 cm allein reichen nicht, weil die
    Propeller über den Sensor hinausragen und die Drohne bei 0,5 m/s
    schneller dort ist, als die Meldung ankommt. Die Bremse lässt sie
    bei 15 cm stehen, die 10 cm sind nur noch für Überraschungen da
    (etwas kommt plötzlich von der Seite).
 4. Echte Landung: Sie sinkt mit 0,3 m/s bis zum Boden. Vorher fiel sie
    aus 30 cm in unter einer Sekunde.
 5. Egal was passiert (Strg+C, Programmfehler, Controller abgezogen),
    sie landet. Bei Akku unter 3,20 V (2 s lang) landet sie auch.
 6. Vor dem Start wird geprüft: Decks da? Akku voll genug? Sticks in
    der Mitte? Platz drumherum? Der Kalman wird zurückgesetzt wie in
    30_fliegen.py.

Tasten
------
  B oder START    landen (in beiden Modi)
  START nochmal   während der Landung: Motoren sofort aus (Not-Aus)
  Strg+C          landen, ein zweites Strg+C: Motoren aus

Achsen wie in 2.1 und 30_fliegen.py:
  linker Stick    hoch/runter und drehen
  rechter Stick   vor/zurück und seitlich

Dateien (alle neben diesem Skript)
----------------------------------
  aufnahme_<Zeit>.csv        was geflogen wurde, Grundlage fürs Replay
  replay_<Zeit>.csv          was beim Nachfliegen wirklich gesendet wurde
  flug_<Modus>_<Zeit>.txt    alles, was auf dem Bildschirm stand
"""
import os

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
# Controller auch dann lesen, wenn das Konsolenfenster nicht vorne ist
os.environ.setdefault('SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS', '1')

import csv
import glob
import math
import sys
import threading
import time
import traceback
from datetime import datetime

import cflib.crtp
import pygame
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.log import LogConfig
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
from cflib.utils import uri_helper

# -----------------------------------------------------------------------------
# KONFIGURATION
# -----------------------------------------------------------------------------
URI = uri_helper.uri_from_env(default='radio://0/80/2M/E7E7E7E7E7')
HIER = os.path.dirname(os.path.abspath(__file__))

HZ_RATE = 20                # Regel- und Aufzeichnungsrate
TAKT = 1.0 / HZ_RATE

# Steuerung (unverändert aus 2.1)
DEADZONE = 0.12
EXPO = 1.80
RAMPE = 0.25
MAX_SPEED = 0.50            # m/s
MAX_YAW = 90.0              # Grad/s
STEIG_RATE = 0.45           # m/s

START_HOEHE = 0.30
MIN_HOEHE = 0.20
MAX_HOEHE = 1.30

# Schutz
NOT_STOPP_ABSTAND = 0.10    # m, darunter: Notlandung
BREMS_ABSTAND = 0.50        # m, ab hier wird gedrosselt
HALTE_ABSTAND = 0.15        # m, hier steht sie (Luft bis zur Notlandung)
ENG_FOLGE = 2               # so viele VERSCHIEDENE Messungen unter 10 cm
ENG_ZEIT = 0.12             # s unter 10 cm (Drohnenzeit): auch Notlandung.
                            # Eine Messung steht höchstens 0,10 s da, ab
                            # 0,12 s sind es zwei Messungen, auch gleiche.
SENSOR_MIN = 0.03           # m, kleinere Werte: "ganz nah" oder Ausreißer
NAH_GRENZE = 0.30           # m, war der letzte Wert darunter, war etwas nah
HALTEN_MAX = 1.0            # s, so lange wird ein naher Wert höchstens gehalten
DECKEN_ABSTAND = 0.40       # m, weniger frei nach oben: sinken
DATEN_ALT = 0.5             # s, älter = Sensoren blind

# Höhe (neu in 3.2)
SPRUNG = 0.12               # m in einem Takt: Möbelkante unter ihr
VORLAUF = 0.15              # m, beim Steigen höchstens so weit über der Messung
HOEHE_VERLOREN = 0.10       # m, darunter obwohl sie höher soll: Fahrt stoppen

# Wegkorrektur im Replay (neu in 3.2)
KORR_K = 1.0                # 1/s: 10 cm daneben ergibt 0,1 m/s zurück
KORR_MAX = 0.20             # m/s, mehr Korrektur gibt es nicht
GIER_K = 2.0                # 1/s: 10 Grad daneben ergibt 20 Grad/s zurück
GIER_KORR_MAX = 30.0        # Grad/s
GIER_FEHLER_AUS = 45.0      # Grad daneben: Korrektur aus (auch bei falschem
                            # Vorzeichen, dann wächst der Fehler bis hierher)
WEG_FEHLER_AUS = 1.0        # m daneben: Korrektur aus
POS_ALT = 0.5               # s, ältere Positionsdaten werden nicht benutzt

# Kalman-Reset prüfen (neu in 3.3, wie flow_ranger_heimflug.py 2.3)
KALMAN_WEG = 0.10           # m, so genau muss der Reset sitzen
KALMAN_DREH = 10.0          # Grad, ebenso
KALMAN_ZEIT = 2.0           # s nach dem Reset, so lange wird geprüft
KALMAN_RUHIG = 0.30         # s am Stück am Soll: Reset hat gegriffen
KALMAN_VERSUCHE = 3
PARAM_ACK = 1.0             # s auf die Bestätigung eines Parameters warten

# Akku (die Akkus sind verbraucht, siehe Memory "Akkus sind durch")
AKKU_START = 3.80           # V, darunter Rückfrage
AKKU_MINIMUM = 3.60         # V, darunter kein Start
# Im Flug zählt die Spannung UNTER LAST. Am 13.09.2026 brach ein Akku mit
# 4,05 V in Ruhe beim Schweben sofort auf 3,38 V ein und fiel beim Steigen
# auf 3,27 V. Nach der Landung stand er wieder bei 3,97 V, war also nicht
# leer, sondern verbraucht. Die alte Grenze von 3,30 V für 0,5 s hat
# deshalb nach 4 s gelandet. Die Firmware selbst meldet "Akku schwach"
# erst unter 3,2 V für 5 s, "kritisch" unter 3,0 V
# (platform_defaults_cf2.h). Wir landen bei 3,2 V für 2 s, also früher
# als die Firmware warnt.
AKKU_LEER = 3.20            # V unter Last, im Flug darunter: landen
AKKU_TAKTE = 40             # so viele Messungen hintereinander (2 s)

# Gas (für den schwereren 350-mAh-Akku), in % von 65535. Gemessen wird
# jeder Motor, denn der stärkste stößt zuerst an (Memory "Motorsättigung
# statt Vollgas"). stabilizer.thrust ist nur der Sollwert.
GAS_KNAPP = 90.0            # %, stärkster Motor beim Schweben: Warnung
GAS_ANSCHLAG = 99.0         # %, ein Motor hier: keine Reserve mehr
MOTOREN = ('motor.m1', 'motor.m2', 'motor.m3', 'motor.m4')

# Wird mit "maxakku" beim Start eingeschaltet (siehe main). Dann gibt es
# keine Akkuprüfung, weder vor dem Start noch im Flug.
MAX_AKKU = False
AKKU_AM_ENDE = 3.0          # s am Boden, obwohl sie fliegen soll: Motoren aus

# Start und Landung
ABHEBE_TEMPO = 0.30         # m/s
SINK_TEMPO = 0.30           # m/s
SINK_TEMPO_NOT = 0.50       # m/s
BODEN = 0.07                # m, darunter gilt sie als gelandet
BODEN_NACHLAUF = 1.5        # s, danach Motoren aus, auch ohne Bodenmessung

COUNTDOWN_AUFNAHME = 3
COUNTDOWN_REPLAY = 3

# Xbox-Controller unter pygame 2.6 (wie 30_fliegen.py)
KNOPF_B = 1
KNOPF_START = 7
ACHSEN = {'drehen': (0, -1), 'hoehe': (1, -1),
          'seit': (2, -1), 'vor': (3, -1)}

SEITEN = [('range.front', 'vorne'), ('range.back', 'hinten'),
          ('range.left', 'links'), ('range.right', 'rechts')]
ALLE_SENSOREN = SEITEN + [('range.up', 'oben'), ('range.zrange', 'unten')]
GEFILTERT = SEITEN + [('range.up', 'oben')]
POS_VARIABLEN = ('stateEstimate.x', 'stateEstimate.y', 'stateEstimate.yaw')

# Die ersten 13 Spalten wie in 3.1, damit alte Auswertungen weiterlaufen.
# Die Abstände stehen ROH drin (leer nur bei 8 m und mehr), nicht gefiltert,
# damit man den Filter hinterher nachprüfen kann.
# z_soll_m ist die Höhe über dem Fußboden, z_gesendet_m das, was wirklich
# gesendet wurde (mit Möbel, Decke und Vorlauf).
CSV_KOPF = ['t_s', 'vx_ms', 'vy_ms', 'gier_grad_s', 'z_soll_m', 'z_ist_m',
            'vbat_v', 'vorne_m', 'hinten_m', 'links_m', 'rechts_m', 'oben_m',
            'gebremst', 'unten_m', 'x_m', 'y_m', 'gier_ist_grad',
            'z_gesendet_m', 'moebel_m', 'm1_prozent', 'm2_prozent',
            'm3_prozent', 'm4_prozent', 'schub_prozent']


# -----------------------------------------------------------------------------
# AUSGABE
# -----------------------------------------------------------------------------
_zeilen: list[str] = []


def sag(text=''):
    """Druckt auf den Bildschirm und merkt sich die Zeile für die Datei."""
    print(text, flush=True)
    _zeilen.append(text)


def zahl(wert, form='%.2f'):
    return '-' if wert is None else form % wert


def begrenzt(wert, grenze):
    return max(-grenze, min(grenze, wert))


def wrap(winkel):
    """Winkel in Grad auf -180 .. +180, damit 350 Grad als -10 zählt."""
    return ((winkel + 180.0) % 360.0) - 180.0


def roh_m(mm):
    """Rohwert des Multi-Rangers in m, None ab 8 m (32767 = nichts oder
    ungültig)."""
    if mm is None or mm >= 8000:
        return None
    return mm / 1000.0


def arm(cf, an):
    """Wie in 30_fliegen.py. Die Firmware 2026.08 armt selbst, das hier
    schadet aber nicht. Der Armingstatus wird NIE als Startbedingung
    geprüft."""
    try:
        cf.supervisor.send_arming_request(an)
    except Exception:
        try:
            cf.platform.send_arming_request(an)
        except Exception:
            pass


class Abbruch(Exception):
    """Vor dem Abheben abgebrochen. Die Motoren liefen noch nicht."""


class Takt:
    """Hält die Schleife auf 20 Hz, ohne dass sich Verzögerungen addieren."""

    def __init__(self):
        self.naechster = time.time()

    def warte(self):
        self.naechster += TAKT
        rest = self.naechster - time.time()
        if rest > 0:
            time.sleep(rest)
        else:
            self.naechster = time.time()


# -----------------------------------------------------------------------------
# DIE DROHNE
# -----------------------------------------------------------------------------
class FlowRanger:
    def __init__(self, pad):
        self.pad = pad
        self.cf = None
        self.lg = None
        self.nullpunkt = {}
        self.glatt = {'vor': 0.0, 'seit': 0.0, 'dreh': 0.0, 'hoch': 0.0}

        # Wird von den Log-Callbacks (eigener Thread der cflib) beschrieben
        self.d = {}                 # Rohwerte
        self.d_zeit = 0.0
        self.d_fw = 0.0             # Zeitstempel der Drohne in s
        self.roh = {}               # letzter Rohwert je Sensor (mm)
        self.gef = {}               # gefilterter Abstand in m oder None
        self.gef_zeit = {}          # wann zuletzt ein echter Wert kam
        self.nah = {name: 0 for name, _ in SEITEN}
        self.nah_seit = {name: None for name, _ in SEITEN}
        self.nah_wert = {name: None for name, _ in SEITEN}
        self.akku_leer = 0
        self.funk_weg = False
        self.z_vorher = None
        self.sprung_summe = 0.0
        self.pos = None             # (x, y, yaw) aus FlowRangerPos
        self.pos_zeit = 0.0
        self.gas = {}               # motor.m1-m4, stabilizer.thrust in %
        self.gas_zeit = 0.0

        self.lg_pos = None
        self.lg_gas = None
        self.in_luft = False
        self.z_soll = 0.0           # Höhe über dem Fußboden
        self.z_gesendet = 0.0
        self.moebel_gemeldet = 0.0
        self.hoehe_weg = False
        self.korr_an = False
        self.korr_grund = 'nur im Replay'
        self.weg_jetzt = None
        self.akku_anfang = None
        self.akku_tief = None
        self.akku_schweben = []
        self.gas_schweben = []      # (Mittel, stärkster) in den ersten 2 s
        self.gas_gemeldet = False
        self.stat = {'takte': 0, 'gebremst': 0, 'decke': 0, 'vorlauf': 0,
                     'gas_max': None, 'gas_anschlag': 0,
                     'hoehe_weg': 0, 'moebel_max': 0.0,
                     'weg_n': 0, 'weg_summe': 0.0, 'weg_max': 0.0,
                     'gier_max': 0.0, 'ohne_pos': 0,
                     'min': {name: None for name, _ in SEITEN},
                     'dauer': 0.0}

    # ------------------------------------------------------------ Sensoren
    def _filtern(self, name, mm, jetzt):
        """Gibt (Abstand in m oder None, gehalten) zurück.

        Der Multi-Ranger schickt jede ungültige Messung als 32767 mm, auch
        wenn etwas ZU NAH ist (multiranger.c: filterMask lässt nur
        RANGE_VALID durch). Das sieht aus wie "nichts gesehen". War der
        letzte Wert nah, wird er deshalb gehalten, höchstens HALTEN_MAX.
        Werte unter 3 cm sind "ganz nah", wenn vorher etwas nah war (oder
        noch nie etwas kam), sonst ein Ausreißer: Aus 30 cm in 0,1 s auf
        unter 3 cm wären 2,7 m/s, so schnell fliegt sie nicht."""
        nie = name not in self.gef
        alt = self.gef.get(name)
        nah = alt is not None and alt < NAH_GRENZE
        frisch = jetzt - self.gef_zeit.get(name, 0.0) < HALTEN_MAX
        if mm >= 8000:
            if nah and frisch:
                return alt, True
            return None, False
        m = mm / 1000.0
        if m < SENSOR_MIN:
            if nie or nah:
                return SENSOR_MIN, False
            if frisch:
                return alt, True
            return SENSOR_MIN, False    # bleibt es dabei, ist es echt
        return m, False

    def _empfangen(self, zeitstempel, daten, konf):
        jetzt = time.time()
        # Die Zeit der Drohne selbst (ms): Funklöcher und verspätete Pakete
        # verschieben sie nicht, anders als die Zeit am PC.
        fw = zeitstempel / 1000.0
        for name, _ in GEFILTERT:
            mm = daten.get(name)
            if mm is None:
                continue
            neu = mm != self.roh.get(name)
            self.roh[name] = mm
            m, gehalten = self._filtern(name, mm, jetzt)
            self.gef[name] = m
            if not gehalten:
                self.gef_zeit[name] = jetzt
            if name == 'range.up':
                continue
            # Ein einzelner Wert unter 10 cm ist kein Befund. Die Sensoren
            # messen mit 10 Hz, das Log kommt mit 20 Hz: Jede Messung
            # steht meist zweimal da. Deshalb zählen nur NEUE Rohwerte.
            # Bleibt der Wert gleich (oder wird gehalten), greift die Zeit.
            if m is not None and m < NOT_STOPP_ABSTAND:
                seit = self.nah_seit[name]
                if seit is None or fw < seit:   # fw < seit: Zähler übergelaufen
                    self.nah_seit[name] = fw
                if neu and not gehalten:
                    self.nah[name] += 1
                self.nah_wert[name] = m
            else:
                self.nah[name] = 0
                self.nah_seit[name] = None
        self.d.update(daten)
        self.d_zeit = jetzt
        self.d_fw = fw

        # Möbelkante: Die Höhe bezieht sich auf die Fläche direkt unter
        # ihr. Springt sie in einem Takt um mehr als SPRUNG, war das kein
        # Flug, sondern eine Kante. Aufsummieren, damit hin und zurück
        # sich aufhebt.
        z = daten.get('stateEstimate.z')
        if z is not None:
            if (self.in_luft and self.z_vorher is not None
                    and abs(z - self.z_vorher) > SPRUNG):
                self.sprung_summe += z - self.z_vorher
            self.z_vorher = z

        v = daten.get('pm.vbat')
        if self.in_luft and v is not None and v > 0.5:
            if self.akku_tief is None or v < self.akku_tief:
                self.akku_tief = v
        if v is not None and 0.5 < v < AKKU_LEER:
            self.akku_leer += 1
        else:
            self.akku_leer = 0

    def _funk_weg(self, uri, meldung):
        self.funk_weg = True
        print('\n  !!! FUNKVERBINDUNG VERLOREN: %s' % meldung, flush=True)

    def _pos_empfangen(self, zeitstempel, daten, konf):
        try:
            self.pos = (daten['stateEstimate.x'], daten['stateEstimate.y'],
                        daten['stateEstimate.yaw'])
            self.pos_zeit = time.time()
        except KeyError:
            pass

    def position(self):
        """(x, y, yaw) oder None, wenn die Daten fehlen oder zu alt sind."""
        if self.pos is None or time.time() - self.pos_zeit > POS_ALT:
            return None
        return self.pos

    def _gas_empfangen(self, zeitstempel, daten, konf):
        self.gas = {name: 100.0 * wert / 65535.0
                    for name, wert in daten.items() if wert is not None}
        self.gas_zeit = time.time()

    def motoren(self):
        """(Mittel, stärkster Motor) in %, oder None ohne frische Daten."""
        werte = [self.gas[n] for n in MOTOREN if n in self.gas]
        if len(werte) < 4 or time.time() - self.gas_zeit > DATEN_ALT:
            return None
        return sum(werte) / 4.0, max(werte)

    def schwebegas(self):
        """(Mittel, stärkster Motor) über die ersten 2 s Schweben."""
        if not self.gas_schweben:
            return None
        n = len(self.gas_schweben)
        return (sum(g[0] for g in self.gas_schweben) / n,
                sum(g[1] for g in self.gas_schweben) / n)

    def gas_melden(self):
        g = self.schwebegas()
        if g is None:
            sag('  Schwebegas: keine Daten.')
            return
        sag('  Schwebegas: im Mittel %.0f %%, stärkster Motor %.0f %% '
            '(alter Akku: 68-71 %%, stärkster 74-81 %%).' % g)
        if g[1] > GAS_KNAPP:
            sag('  ACHTUNG: wenig Reserve zum Steigen. Tief bleiben, '
                'langsam steigen.')

    def abstand(self, name):
        """Gefilterter Abstand in m, oder None bei 'nichts gesehen'."""
        return self.gef.get(name)

    def unten(self):
        return roh_m(self.d.get('range.zrange'))

    def versatz(self):
        """Wie viel die Fläche unter ihr höher liegt als der Fußboden beim
        Start, negativ gezählt. Nur Möbel (nach oben) werden
        herausgerechnet. Geht es tiefer als beim Start, sinkt sie mit,
        das ist die sichere Richtung."""
        return min(0.0, self.sprung_summe)

    def z_senden(self, z_wunsch, vorlauf=True, boden=MIN_HOEHE):
        """Macht aus der Wunschhöhe über dem Fußboden die Höhe, die
        gesendet wird. Gibt (z_gesendet, grund, versatz) zurück, grund ist
        'decke', 'vorlauf' oder None. Die Mindesthöhe hat Vorrang vor
        allem anderen."""
        versatz = self.versatz()
        z = z_wunsch + versatz
        grund = None
        z_ist = self.d.get('stateEstimate.z')
        oben = self.abstand('range.up')
        if z_ist is not None:
            # Decke: z_ist + oben ist die Decke im selben Bezug wie z.
            if oben is not None:
                deckel = z_ist + oben - DECKEN_ABSTAND
                if z > deckel:
                    z, grund = deckel, 'decke'
            # Vorlauf nur beim Steigen. Hängt sie weit hinterher, wickelt
            # der Höhenregler auf und schießt danach über (Flug 02:08).
            if (vorlauf and z_wunsch > self.z_soll + 1e-6
                    and z > z_ist + VORLAUF):
                z = z_ist + VORLAUF
                grund = grund or 'vorlauf'
        return max(boden, z), grund, versatz

    def abstaende_text(self):
        teile = []
        for name, wo in ALLE_SENSOREN:
            m = self.unten() if name == 'range.zrange' else self.abstand(name)
            teile.append('%s %s' % (wo, zahl(m)))
        return '   '.join(teile)

    def decke_frei(self):
        oben = self.abstand('range.up')
        return oben is None or oben > DECKEN_ABSTAND

    def gefahr(self):
        """(Grund, schnell) oder None."""
        if self.funk_weg:
            return 'Funkverbindung verloren', True
        alt = time.time() - self.d_zeit
        if alt > DATEN_ALT:
            return 'seit %.1f s keine Sensordaten' % alt, False
        for name, wo in SEITEN:
            seit = self.nah_seit[name]
            # Dauer in Drohnenzeit, damit ein Funkloch nicht als Hindernis
            # zählt und ein verspätetes Paket keine Messung verlängert
            lange = seit is not None and self.d_fw - seit >= ENG_ZEIT
            if self.nah[name] >= ENG_FOLGE or lange:
                return ('Hindernis %s bei %s m'
                        % (wo, zahl(self.nah_wert[name])), True)
        if not MAX_AKKU and self.akku_leer >= AKKU_TAKTE:
            return 'Akku leer (%.2f V)' % self.d.get('pm.vbat', 0.0), False
        return None

    def bremsen(self, vx, vy):
        """Drosselt nur die Fahrt AUF ein Hindernis zu. Wegfliegen geht
        immer. Zwischen 50 und 15 cm fällt die erlaubte Geschwindigkeit
        gleichmäßig von 0,5 m/s auf null.

        Nicht bis 10 cm bremsen: Dann kriecht sie genau an die Grenze
        der Notlandung heran (in der Simulation bis 11 cm), und in echt
        schiebt die Verzögerung sie darüber."""
        def grenze(name):
            m = self.abstand(name)
            if m is None or m >= BREMS_ABSTAND:
                return MAX_SPEED
            if m <= HALTE_ABSTAND:
                return 0.0
            return MAX_SPEED * ((m - HALTE_ABSTAND)
                                / (BREMS_ABSTAND - HALTE_ABSTAND))

        if vx > 0:
            vx2 = min(vx, grenze('range.front'))
        else:
            vx2 = max(vx, -grenze('range.back'))
        if vy > 0:                      # positiv = links
            vy2 = min(vy, grenze('range.left'))
        else:
            vy2 = max(vy, -grenze('range.right'))
        return vx2, vy2, (abs(vx2 - vx) > 1e-6 or abs(vy2 - vy) > 1e-6)

    def wegkorrektur(self, vx, vy, gier, x_a, y_a, yaw_a, t):
        """Replay: zieht sie sanft auf den aufgezeichneten Weg zurück.
        x_a, y_a, yaw_a sind Position und Richtung aus der Aufnahme in
        diesem Takt. Beide Flüge beginnen nach dem Kalman-Reset bei
        x = y = yaw = 0, gemessen wird also relativ zum Startpunkt."""
        pos = self.position()
        if x_a is None or y_a is None or yaw_a is None:
            return vx, vy, gier
        if pos is None:
            self.stat['ohne_pos'] += 1
            return vx, vy, gier
        x, y, yaw = pos
        d_gier = wrap(yaw_a - yaw)
        ex, ey = x_a - x, y_a - y
        weg = math.hypot(ex, ey)
        self.weg_jetzt = weg
        s = self.stat
        s['weg_n'] += 1
        s['weg_summe'] += weg
        s['weg_max'] = max(s['weg_max'], weg)
        s['gier_max'] = max(s['gier_max'], abs(d_gier))
        if not self.korr_an:
            return vx, vy, gier
        if abs(d_gier) > GIER_FEHLER_AUS or weg > WEG_FEHLER_AUS:
            self.korr_an = False
            if abs(d_gier) > GIER_FEHLER_AUS:
                self.korr_grund = ('aus ab %.1f s: Richtung %.0f Grad daneben'
                                   % (t, d_gier))
            else:
                self.korr_grund = ('aus ab %.1f s: %.2f m daneben' % (t, weg))
            sag('  Wegkorrektur %s. Sie fliegt ab jetzt nur noch nach.'
                % self.korr_grund)
            return vx, vy, gier

        # Vorsteuerung: vx, vy gelten im Körper der Drohne. Zeigt sie um
        # d_gier anders als in der Aufnahme, die Fahrt um d_gier drehen,
        # damit sie im Raum dieselbe Richtung nimmt.
        c, sn = math.cos(math.radians(d_gier)), math.sin(math.radians(d_gier))
        vx2 = c * vx - sn * vy
        vy2 = sn * vx + c * vy
        # Wegfehler aus dem Raum in den Körper der Drohne drehen
        c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        ex_b = c * ex + sn * ey
        ey_b = -sn * ex + c * ey
        vx2 += begrenzt(KORR_K * ex_b, KORR_MAX)
        vy2 += begrenzt(KORR_K * ey_b, KORR_MAX)
        betrag = math.hypot(vx2, vy2)
        if betrag > MAX_SPEED:
            vx2 *= MAX_SPEED / betrag
            vy2 *= MAX_SPEED / betrag
        # Positive Gierrate = gegen den Uhrzeigersinn = yaw steigt
        gier2 = begrenzt(gier + begrenzt(GIER_K * d_gier, GIER_KORR_MAX),
                         MAX_YAW)
        return vx2, vy2, gier2

    # ------------------------------------------------------------ Controller
    def nullpunkt_messen(self):
        """Ruhelage der Sticks, wie in 30_fliegen.py. Der Xbox-Nullpunkt
        springt bei jedem Einschalten des Controllers."""
        if self.pad is None:
            return
        sag('  Messe die Ruhelage der Sticks, bitte NICHT anfassen ...')
        proben = {}
        for _ in range(30):
            pygame.event.pump()
            for nr, _r in ACHSEN.values():
                if nr < self.pad.get_numaxes():
                    proben.setdefault(nr, []).append(self.pad.get_axis(nr))
            time.sleep(0.02)
        schief = False
        for nr, werte in proben.items():
            mittel = sum(werte) / len(werte)
            if abs(mittel) > 0.25:
                # Wahrscheinlich angefasst. Diesen Wert NICHT übernehmen,
                # sonst fährt sie beim Loslassen in die Gegenrichtung.
                self.nullpunkt[nr] = 0.0
                schief = True
            else:
                self.nullpunkt[nr] = mittel
        if schief:
            sag('  ACHTUNG: Ein Stick stand weit aus der Mitte und wurde '
                'nicht übernommen.')
        else:
            sag('  Sticks gemessen.')

    def stick(self, name):
        if self.pad is None:
            return 0.0
        nr, richtung = ACHSEN[name]
        if nr >= self.pad.get_numaxes():
            return 0.0
        x = (self.pad.get_axis(nr) - self.nullpunkt.get(nr, 0.0)) * richtung
        x = max(-1.0, min(1.0, x))
        if abs(x) < DEADZONE:
            return 0.0
        rest = (abs(x) - DEADZONE) / (1.0 - DEADZONE)
        return math.copysign(rest ** EXPO, x)

    def glaette(self, name, ziel):
        self.glatt[name] += (ziel - self.glatt[name]) * RAMPE
        if abs(self.glatt[name]) < 0.005:
            self.glatt[name] = 0.0
        return self.glatt[name]

    def tasten(self):
        """Liest ALLE Controller-Ereignisse seit dem letzten Aufruf.
        Gibt 'weg', 'start', 'b' oder None zurück. Ein Druck zählt genau
        einmal, es gibt also nichts zu entprellen und nichts hängt fest."""
        was = None
        for e in pygame.event.get():
            if e.type == pygame.JOYDEVICEREMOVED:
                was = 'weg'
            elif e.type == pygame.JOYBUTTONDOWN and was != 'weg':
                if e.button == KNOPF_START:
                    was = 'start'
                elif e.button == KNOPF_B and was is None:
                    was = 'b'
        return was

    def warten(self, sekunden):
        """Wartezeit am Boden, in der B/START trotzdem abbrechen."""
        ende = time.time() + sekunden
        while time.time() < ende:
            taste = self.tasten()
            if taste in ('start', 'b'):
                raise Abbruch('Taste gedrückt')
            if taste == 'weg':
                raise Abbruch('Controller getrennt')
            if self.funk_weg:
                raise Abbruch('Funkverbindung verloren')
            time.sleep(0.01)

    # ------------------------------------------------------------ Motoren
    def senden(self, vx, vy, gier, z):
        self.cf.commander.send_hover_setpoint(vx, vy, gier, z)

    def motoren_aus(self, not_aus=False):
        for _ in range(3):
            try:
                self.cf.commander.send_stop_setpoint()
            except Exception:
                pass
            if not_aus:
                try:
                    self.cf.supervisor.send_emergency_stop()
                except Exception:
                    pass
            time.sleep(0.05)
        try:
            self.cf.commander.send_notify_setpoint_stop()
        except Exception:
            pass
        arm(self.cf, False)
        self.in_luft = False

    # ------------------------------------------------------------ Vorbereitung
    def verbinden(self, cf):
        self.cf = cf
        cf.connection_lost.add_callback(self._funk_weg)

        def deck(name):
            try:
                return int(float(cf.param.get_value(name)))
            except Exception:
                return 0

        flow = deck('deck.bcFlow2')
        ranger = deck('deck.bcMultiranger')
        sag('  Flow Deck: %s   Multi-Ranger: %s'
            % ('da' if flow else 'FEHLT', 'da' if ranger else 'FEHLT'))
        if not flow:
            raise Abbruch('ohne Flow Deck kann sie die Höhe nicht halten')
        if not ranger:
            raise Abbruch('ohne Multi-Ranger gibt es keinen Hindernisschutz')

        # Ein einziges Log mit 50 ms: 6 x 2 + 2 x 4 = 20 Byte, passt in
        # ein Paket. Kein eigener Thread, der Callback schreibt direkt.
        lg = LogConfig(name='FlowRanger', period_in_ms=50)
        for name, _ in ALLE_SENSOREN:
            lg.add_variable(name, 'uint16_t')
        for name in ('pm.vbat', 'stateEstimate.z'):
            try:
                if cf.log.toc.get_element_by_complete_name(name) is not None:
                    lg.add_variable(name, 'float')
            except Exception:
                pass
        cf.log.add_config(lg)
        lg.data_received_cb.add_callback(self._empfangen)
        lg.start()
        self.lg = lg

        # Zweites Log für Position und Richtung: 3 x 4 = 12 Byte. In das
        # erste passt es nicht mehr (höchstens 26 Byte pro Paket).
        try:
            for name in POS_VARIABLEN:
                if cf.log.toc.get_element_by_complete_name(name) is None:
                    raise KeyError(name)
            lp = LogConfig(name='FlowRangerPos', period_in_ms=50)
            for name in POS_VARIABLEN:
                lp.add_variable(name, 'float')
            cf.log.add_config(lp)
            lp.data_received_cb.add_callback(self._pos_empfangen)
            lp.start()
            self.lg_pos = lp
        except Exception as e:
            self.lg_pos = None
            sag('  Wegdaten (x, y, Richtung) nicht verfügbar: %s' % e)

        # Drittes Log für das Gas: 4 x 2 + 4 = 12 Byte, 10-mal pro Sekunde
        # reicht. Fehlt es, fliegt sie trotzdem, nur ohne Gasmeldung.
        try:
            lgg = LogConfig(name='FlowRangerGas', period_in_ms=100)
            for name in MOTOREN:
                if cf.log.toc.get_element_by_complete_name(name) is None:
                    raise KeyError(name)
                lgg.add_variable(name, 'uint16_t')
            if cf.log.toc.get_element_by_complete_name(
                    'stabilizer.thrust') is not None:
                lgg.add_variable('stabilizer.thrust', 'float')
            cf.log.add_config(lgg)
            lgg.data_received_cb.add_callback(self._gas_empfangen)
            lgg.start()
            self.lg_gas = lgg
        except Exception as e:
            self.lg_gas = None
            sag('  Gas der Motoren nicht verfügbar: %s' % e)

        time.sleep(0.6)
        if time.time() - self.d_zeit > DATEN_ALT:
            raise Abbruch('es kommen keine Sensordaten an')
        if self.lg_pos is not None and self.position() is None:
            sag('  Wegdaten kommen nicht an.')

        volt = self.d.get('pm.vbat')
        self.akku_anfang = volt
        if volt is None or volt <= 0.5:
            sag('  Akku: kein Messwert.')
        elif MAX_AKKU:
            sag('  Akku %.2f V. MAXAKKU: keine Akkuprüfung.' % volt)
        elif volt < AKKU_MINIMUM:
            raise Abbruch('Akku %.2f V, zu leer zum Abheben. Erst laden.'
                          % volt)
        elif volt < AKKU_START:
            sag('  Akku %.2f V, unter %.2f V wird es knapp.'
                % (volt, AKKU_START))
            antwort = input('  Trotzdem fliegen? (j/n): ').strip().lower()
            sag('  Antwort: %s' % (antwort or '-'))
            if antwort != 'j':
                raise Abbruch('Akku zu schwach, nicht gestartet')
        else:
            sag('  Akku %.2f V, gut.' % volt)

    def param_setzen(self, name, wert):
        """Setzt einen Parameter und wartet, bis die Drohne ihn bestätigt.
        True = bestätigt, False = keine Antwort in PARAM_ACK s."""
        gruppe, kurz = name.split('.')
        da = threading.Event()

        def bestaetigt(_name, _wert):
            da.set()

        self.cf.param.add_update_callback(group=gruppe, name=kurz,
                                          cb=bestaetigt)
        try:
            self.cf.param.set_value(name, wert)
            ende = time.time() + PARAM_ACK
            while not da.is_set() and time.time() < ende:
                self.warten(0.02)
            return da.is_set()
        finally:
            self.cf.param.remove_update_callback(group=gruppe, name=kurz,
                                                 cb=bestaetigt)

    def kalman_nullen(self):
        """Setzt die Schätzung auf x = y = 0, Richtung 0 und prüft, ob es
        gegriffen hat (aus flow_ranger_heimflug.py 2.3, kalman_setzen).
        Die Startwerte (initialX usw.) werden ausdrücklich auf 0 gesetzt:
        Das Heimflug-Skript lässt dort die Landestelle stehen, bis die
        Drohne ausgeschaltet wird. Die Motoren sind dabei aus.
        Ohne Wegdaten geht keine Prüfung, dann nur Reset wie früher."""
        toc = self.cf.param.toc
        werte = [(n, '0') for n in ('kalman.initialX', 'kalman.initialY',
                                    'kalman.initialZ', 'kalman.initialYaw')
                 if toc.get_element_by_complete_name(n) is not None]

        def am_start(pos):
            return (pos is not None
                    and math.hypot(pos[0], pos[1]) <= KALMAN_WEG
                    and abs(wrap(pos[2])) <= KALMAN_DREH)

        if self.lg_pos is None:
            for name, wert in werte:
                self.param_setzen(name, wert)
            self.cf.param.set_value('kalman.resetEstimation', '1')
            self.warten(0.2)
            self.cf.param.set_value('kalman.resetEstimation', '0')
            self.warten(1.5)
            sag('  Reset ohne Prüfung (keine Wegdaten).')
            return

        fehler = ''
        for versuch in range(1, KALMAN_VERSUCHE + 1):
            fehlt = [name for name, wert in werte
                     if not self.param_setzen(name, wert)]
            if not self.param_setzen('kalman.resetEstimation', '1'):
                fehlt.append('kalman.resetEstimation')
            t0 = time.time()
            ruhig_seit = None
            geschafft = False
            zurueck = False
            while time.time() - t0 < KALMAN_ZEIT:
                self.warten(0.05)
                if not zurueck and time.time() - t0 >= 0.2:
                    self.cf.param.set_value('kalman.resetEstimation', '0')
                    zurueck = True
                if am_start(self.position()):
                    if ruhig_seit is None:
                        ruhig_seit = time.time()
                    elif time.time() - ruhig_seit >= KALMAN_RUHIG:
                        geschafft = True
                        break
                else:
                    ruhig_seit = None
            if not zurueck:
                self.cf.param.set_value('kalman.resetEstimation', '0')
            pos = self.position()
            if geschafft and pos is not None:
                sag('  Schätzung steht auf x %.2f m, y %.2f m, Richtung '
                    '%.0f Grad.' % pos)
                return
            if pos is None:
                fehler = 'nach dem Kalman-Reset keine Positionsdaten'
            else:
                fehler = ('Kalman-Reset hat nicht gegriffen: ist x %.2f y '
                          '%.2f %.0f Grad statt 0' % pos)
            if fehlt:
                fehler += ('. Die Drohne hat %s nicht bestätigt (Funk)'
                           % ', '.join(n.split('.')[1] for n in fehlt))
            if versuch < KALMAN_VERSUCHE:
                sag('  %s.' % fehler)
                sag('  Versuch %d von %d ...' % (versuch + 1,
                                                 KALMAN_VERSUCHE))
                self.warten(0.5)
        sag('  Tipp: Drohne am Startpunkt aus- und wieder einschalten, '
            'dann steht die Schätzung von selbst auf 0.')
        raise Abbruch(fehler)

    def startklar_machen(self, countdown):
        pygame.event.clear()        # alte Tastendrücke verwerfen
        sag()
        sag('  Drohne jetzt frei hinstellen. B oder START bricht ab.')
        for i in range(countdown, 0, -1):
            sag('  Start in %2d s   %s' % (i, self.abstaende_text()))
            self.warten(1.0)

        # Sticks müssen in der Mitte stehen, sonst fährt sie sofort los
        if self.pad is not None:
            t0 = time.time()
            gemeldet = False
            while any(self.stick(n) != 0.0 for n in ACHSEN):
                if not gemeldet:
                    sag('  Sticks loslassen, sie müssen in der Mitte stehen.')
                    gemeldet = True
                if time.time() - t0 > 10.0:
                    raise Abbruch('Sticks stehen nicht in der Mitte')
                self.warten(0.05)

        # 2 s Umgebung prüfen. Der Median, kein Einzelwert.
        sag('  Prüfe den Platz drumherum (2 s) ...')
        proben = {name: [] for name, _ in ALLE_SENSOREN}
        ende = time.time() + 2.0
        while time.time() < ende:
            for name, _ in ALLE_SENSOREN:
                m = self.unten() if name == 'range.zrange' \
                    else self.abstand(name)
                if m is not None:
                    proben[name].append(m)
            self.warten(0.05)
        if time.time() - self.d_zeit > DATEN_ALT:
            raise Abbruch('Sensordaten sind abgerissen')

        def median(w):
            w = sorted(w)
            return w[len(w) // 2] if w else None

        teile = []
        for name, wo in ALLE_SENSOREN:
            teile.append('%s %s' % (wo, zahl(median(proben[name]))))
        sag('  Abstände: %s' % '   '.join(teile))
        for name, wo in SEITEN:
            m = median(proben[name])
            if m is not None and m < NOT_STOPP_ABSTAND:
                raise Abbruch('%s nur %.2f m frei, sie würde sofort wieder '
                              'landen' % (wo, m))
            # Am Boden sieht der vordere Sensor oft den Boden selbst: In
            # den Flügen stand dort 0,20 bis 0,21 m, in der
            # Luft dann 1,75 m und mehr (alle 11 Flüge im Ordner HEUTE).
            # Deshalb nur ein Hinweis.
            if m is not None and m < BREMS_ABSTAND:
                sag('  Hinweis: %s %.2f m. Das kann der Boden selbst sein, '
                    'in der Luft wird neu gemessen.' % (wo, m))
        oben = median(proben['range.up'])
        if oben is not None and oben < MIN_HOEHE + DECKEN_ABSTAND:
            raise Abbruch('oben nur %.2f m frei, zu wenig zum Fliegen' % oben)
        if oben is not None and oben < START_HOEHE + DECKEN_ABSTAND:
            sag('  Hinweis: oben nur %.2f m frei, sie steigt kaum.' % oben)

        # Kalman auf den Startpunkt setzen (geprüft seit 3.3), dann armen
        sag('  Kalman zurücksetzen ...')
        self.cf.commander.send_stop_setpoint()
        self.warten(0.1)
        self.cf.commander.send_setpoint(0, 0, 0, 0)
        self.warten(0.1)
        self.kalman_nullen()
        arm(self.cf, True)
        self.warten(0.3)

    # ------------------------------------------------------------ Flug
    def abheben(self, ziel):
        """Steigt auf die Zielhöhe. Schutz und Tasten sind dabei aktiv.
        Gibt (Grund, schnell) zurück, wenn abgebrochen wurde, sonst None."""
        ziel = max(MIN_HOEHE, min(MAX_HOEHE, ziel))
        sag('  Abheben auf %.2f m ...' % ziel)
        # Nach dem Kalman-Reset neu anfangen: Die Möbelsumme gilt ab hier
        self.z_vorher = None
        self.sprung_summe = 0.0
        self.in_luft = True
        self.z_soll = 0.05
        takt = Takt()
        halten_bis = None
        while True:
            taste = self.tasten()
            if taste in ('start', 'b'):
                return 'Taste beim Abheben', False
            if taste == 'weg':
                return 'Controller getrennt', False
            g = self.gefahr()
            if g:
                return g
            if self.z_soll < ziel:
                if self.decke_frei():
                    self.z_soll = min(ziel, self.z_soll + ABHEBE_TEMPO * TAKT)
                else:
                    if self.z_soll < MIN_HOEHE:
                        return 'oben zu wenig Platz zum Abheben', False
                    sag('  Decke nah, Aufstieg endet bei %.2f m.'
                        % self.z_soll)
                    ziel = self.z_soll
            elif halten_bis is None:
                halten_bis = time.time() + 0.5
            elif time.time() > halten_bis:
                break
            # Ohne Vorlauf: Sonst ist das Ziel am Boden nur 15 cm, und ein
            # schwacher Akku hebt womöglich nicht rechtzeitig ab.
            z, _grund, _v = self.z_senden(self.z_soll, vorlauf=False,
                                          boden=0.0)
            self.z_gesendet = z
            self.senden(0.0, 0.0, 0.0, z)
            takt.warte()

        # Hebt sie überhaupt ab? (aus 30_fliegen.py übernommen)
        unten = self.unten()
        if unten is not None and unten < 0.10:
            self.motoren_aus()
            volt = self.d.get('pm.vbat') or 0.0
            sag('  SIE HEBT NICHT AB (gemessen %.2f m). Motoren aus.' % unten)
            if volt and volt < AKKU_MINIMUM:
                sag('  Der Akku ist leer (%.2f V). Laden.' % volt)
            else:
                sag('  Akku %.2f V. Propeller prüfen: verbogen, lose, '
                    'falsch herum?' % volt)
            return 'hebt nicht ab', False
        return None

    def luft_melden(self):
        """Nach dem Abheben die Abstände neu melden. Am Boden sehen die
        Seitensensoren oft den Boden selbst."""
        sag('  In der Luft: %s' % self.abstaende_text())
        for name, wo in SEITEN:
            m = self.abstand(name)
            if m is not None and m <= HALTE_ABSTAND:
                sag('  Hinweis: %s %.2f m, dorthin fährt sie gar nicht.'
                    % (wo, m))
            elif m is not None and m < BREMS_ABSTAND:
                sag('  Hinweis: %s %.2f m, dorthin fährt sie nur gebremst.'
                    % (wo, m))

    def schleife(self, befehl, schreiber):
        """Die eigentliche Flugschleife, gleich für Aufnahme und Replay.
        befehl() liefert (vx, vy, gier, z) oder None am Ende."""
        takt = Takt()
        t0 = time.time()
        naechste_anzeige = t0 + 1.0
        gebremst_zuletzt = False
        boden_seit = None
        while True:
            taste = self.tasten()
            if taste in ('start', 'b'):
                return 'Taste %s gedrückt' % taste.upper(), False
            if taste == 'weg':
                return 'Controller getrennt', False
            g = self.gefahr()
            if g:
                return g

            # MAXAKKU: Sitzt sie am Boden, obwohl sie mindestens 20 cm
            # hoch soll, trägt der Akku sie nicht mehr. Dann nicht mit
            # Vollgas am Boden weiterlaufen lassen, sondern abschalten.
            if MAX_AKKU:
                unten = self.unten()
                if unten is not None and unten < BODEN:
                    if boden_seit is None:
                        boden_seit = time.time()
                    elif time.time() - boden_seit > AKKU_AM_ENDE:
                        self.motoren_aus()
                        return ('Akku am Ende: sie kommt nicht mehr hoch '
                                '(%s V)' % zahl(self.d.get('pm.vbat')),
                                False)
                else:
                    boden_seit = None

            soll = befehl()
            if soll is None:
                return 'Replay zu Ende', False
            t = time.time() - t0
            vx, vy, gier, z = soll[:4]
            if len(soll) > 4:
                vx, vy, gier = self.wegkorrektur(vx, vy, gier,
                                                 *soll[4:7], t=t)

            # Möbel melden (hier im Hauptthread, nicht im Callback)
            moebel = -self.versatz()
            if abs(moebel - self.moebel_gemeldet) > 0.05:
                if moebel > 0.005:
                    sag('  Möbel unter ihr: %.2f m hoch, Höhe angepasst.'
                        % moebel)
                else:
                    sag('  Wieder über dem Boden.')
                self.moebel_gemeldet = moebel
            self.stat['moebel_max'] = max(self.stat['moebel_max'], moebel)

            # Höhe: Wunsch über dem Fußboden, gesendet mit Möbel, Decke
            # und Vorlauf. Das Gesendete wird zurückgeschrieben, damit der
            # Stick nicht gegen die Decke "anspart" und die Landung dort
            # beginnt, wo sie wirklich ist.
            z_wunsch = max(MIN_HOEHE, min(MAX_HOEHE, z))
            z_send, grund, versatz = self.z_senden(z_wunsch)
            if grund == 'decke':
                self.glatt['hoch'] = 0.0
                self.stat['decke'] += 1
            elif grund == 'vorlauf':
                self.stat['vorlauf'] += 1
            self.z_soll = z_send - versatz
            self.z_gesendet = z_send

            # Höhe verloren: Sie soll mindestens MIN_HOEHE hoch, ist aber
            # fast am Boden (Flug 02:11: Akku 3,15 V, danach rutschte sie
            # rückwärts über den Boden). Dann nicht weiterfahren.
            z_ist = self.d.get('stateEstimate.z')
            if z_ist is not None and z_ist < HOEHE_VERLOREN:
                if not self.hoehe_weg:
                    sag('  Höhe verloren (%.2f m, Akku %s V), Fahrt gestoppt.'
                        % (z_ist, zahl(self.d.get('pm.vbat'))))
                    self.hoehe_weg = True
                vx = vy = gier = 0.0
                self.stat['hoehe_weg'] += 1
            elif self.hoehe_weg and z_ist is not None \
                    and z_ist > HOEHE_VERLOREN + 0.05:
                sag('  Wieder auf %.2f m, Fahrt geht weiter.' % z_ist)
                self.hoehe_weg = False

            # Bremsen NACH dem Glätten, und zurückschreiben. Sonst holt
            # die Glättung beim nächsten Takt die alte Fahrt wieder hervor.
            vx, vy, gebremst = self.bremsen(vx, vy)
            self.glatt['vor'], self.glatt['seit'] = vx, vy

            self.senden(vx, vy, gier, z_send)

            vbat = self.d.get('pm.vbat')
            if t < 2.0 and vbat is not None and vbat > 0.5:
                self.akku_schweben.append(vbat)
            gas = self.motoren()
            if gas is not None:
                if t < 2.0:
                    self.gas_schweben.append(gas)
                if self.stat['gas_max'] is None or gas[1] > self.stat['gas_max']:
                    self.stat['gas_max'] = gas[1]
                if gas[1] >= GAS_ANSCHLAG:
                    self.stat['gas_anschlag'] += 1
            if t >= 2.0 and not self.gas_gemeldet:
                self.gas_gemeldet = True
                self.gas_melden()
            self.stat['takte'] += 1
            self.stat['dauer'] = t
            if gebremst:
                self.stat['gebremst'] += 1
                gebremst_zuletzt = True
            for name, _ in SEITEN:
                m = self.abstand(name)
                alt = self.stat['min'][name]
                if m is not None and (alt is None or m < alt):
                    self.stat['min'][name] = m

            if schreiber is not None:
                zeile = ['%.2f' % t, '%.3f' % vx, '%.3f' % vy, '%.1f' % gier,
                         '%.3f' % self.z_soll]
                zeile.append('' if z_ist is None else '%.3f' % z_ist)
                zeile.append('' if vbat is None else '%.2f' % vbat)
                for name in ('range.front', 'range.back', 'range.left',
                             'range.right', 'range.up'):
                    m = roh_m(self.d.get(name))
                    zeile.append('' if m is None else '%.3f' % m)
                zeile.append('1' if gebremst else '0')
                m = self.unten()
                zeile.append('' if m is None else '%.3f' % m)
                pos = self.position()
                if pos is None:
                    zeile += ['', '', '']
                else:
                    zeile += ['%.3f' % pos[0], '%.3f' % pos[1],
                              '%.1f' % pos[2]]
                zeile.append('%.3f' % z_send)
                zeile.append('%.3f' % max(0.0, -versatz))
                frisch = gas is not None
                for name in MOTOREN + ('stabilizer.thrust',):
                    wert = self.gas.get(name) if frisch else None
                    zeile.append('' if wert is None else '%.1f' % wert)
                schreiber.writerow(zeile)

            if time.time() >= naechste_anzeige:
                naechste_anzeige += 1.0
                # Höhe über dem Fußboden, also mit herausgerechnetem Möbel
                z_ist = self.d.get('stateEstimate.z')
                v = self.versatz()
                extra = ''
                if v < -0.005:
                    extra += '   Möbel %.2f m' % -v
                if self.korr_an and self.weg_jetzt is not None:
                    extra += '   Weg %.2f m daneben' % self.weg_jetzt
                if gebremst_zuletzt:
                    extra += '   BREMST'
                sag('  %5.1f s  Höhe %s m (soll %.2f)  Akku %s V  Motor max %s   %s%s'
                    % (t, zahl(None if z_ist is None else z_ist - v),
                       self.z_soll, zahl(self.d.get('pm.vbat')),
                       '-' if gas is None else '%.0f %%' % gas[1],
                       '  '.join('%s %s' % (wo[0], zahl(self.abstand(n)))
                                 for n, wo in SEITEN + [('range.up', 'oben')]),
                       extra))
                gebremst_zuletzt = False
            takt.warte()

    def befehl_sticks(self):
        dreh = self.glaette('dreh', self.stick('drehen') * MAX_YAW)
        vor = self.glaette('vor', self.stick('vor') * MAX_SPEED)
        seit = self.glaette('seit', self.stick('seit') * MAX_SPEED)
        steig = self.glaette('hoch', self.stick('hoehe') * STEIG_RATE)
        return vor, seit, dreh, self.z_soll + steig * TAKT

    def landen(self, schnell=False):
        """Sinkt gleichmäßig bis zum Boden, dann Motoren aus. Ein zweiter
        Druck auf START schaltet sofort ab (Not-Aus)."""
        tempo = SINK_TEMPO_NOT if schnell else SINK_TEMPO
        z = max(self.z_soll, 0.0)           # über dem Fußboden
        sag('  %sLandung aus %.2f m mit %.1f m/s ...'
            % ('NOT-' if schnell else '', z, tempo))
        takt = Takt()
        boden_seit = None
        # Über einem Möbel landet sie darauf, gesendet wird also mit Versatz
        ende = (time.time() + max(0.0, z + self.versatz()) / tempo
                + BODEN_NACHLAUF + 2.0)
        while time.time() < ende:
            if self.tasten() == 'start':
                sag('  START während der Landung: NOT-AUS, Motoren aus.')
                sag('  Sie ist jetzt gesperrt: einmal aus- und einschalten.')
                self.motoren_aus(not_aus=True)
                return
            z = max(0.0, z - tempo * TAKT)
            self.z_soll = z
            z_send = max(0.0, z + self.versatz())
            self.z_gesendet = z_send
            self.senden(0.0, 0.0, 0.0, z_send)
            unten = self.unten()
            if unten is not None and unten < BODEN and z_send < 0.15:
                break
            if z_send <= 0.0:
                if boden_seit is None:
                    boden_seit = time.time()
                elif time.time() - boden_seit > BODEN_NACHLAUF:
                    break
            takt.warte()
        self.motoren_aus()
        sag('  Gelandet, Motoren aus.')


# -----------------------------------------------------------------------------
# AUFNAHMEN
# -----------------------------------------------------------------------------
def _feld(zeile, name):
    """Zahl aus einer CSV-Spalte, None wenn sie fehlt oder leer ist."""
    try:
        return float(zeile[name])
    except (KeyError, ValueError, TypeError):
        return None


def aufnahme_laden(pfad):
    """Liest eine Aufnahme als Liste von (vx, vy, gier, z, x, y, yaw).
    Werte werden auf die Grenzen dieses Skripts geklemmt, auch wenn
    jemand die Datei von Hand geändert hat. Aufnahmen vor 3.2 haben
    keine Wegdaten, dann sind x, y und yaw None."""
    frames = []
    try:
        with open(pfad, encoding='utf-8', newline='') as f:
            for zeile in csv.DictReader(f, delimiter=';'):
                try:
                    vx = begrenzt(float(zeile['vx_ms']), MAX_SPEED)
                    vy = begrenzt(float(zeile['vy_ms']), MAX_SPEED)
                    gier = begrenzt(float(zeile['gier_grad_s']), MAX_YAW)
                    z = max(MIN_HOEHE, min(MAX_HOEHE,
                                           float(zeile['z_soll_m'])))
                except (KeyError, ValueError, TypeError):
                    continue
                frames.append((vx, vy, gier, z, _feld(zeile, 'x_m'),
                               _feld(zeile, 'y_m'),
                               _feld(zeile, 'gier_ist_grad')))
    except OSError:
        pass
    return frames


def mit_wegdaten(frames):
    return any(f[4] is not None for f in frames)


def aufnahme_waehlen():
    dateien = sorted(glob.glob(os.path.join(HIER, 'aufnahme_*.csv')),
                     key=os.path.getmtime, reverse=True)[:5]
    if not dateien:
        sag('  Keine Aufnahme gefunden (aufnahme_*.csv in %s).' % HIER)
        sag('  Erst mit [1] einen Flug aufzeichnen.')
        return None, None
    sag()
    sag('  Die neuesten Aufnahmen:')
    geladen = []
    for i, pfad in enumerate(dateien, 1):
        frames = aufnahme_laden(pfad)
        geladen.append(frames)
        if frames:
            sag('  [%d] %s   %5.1f s, bis %.2f m hoch, %s Wegdaten'
                % (i, os.path.basename(pfad), len(frames) * TAKT,
                   max(f[3] for f in frames),
                   'mit' if mit_wegdaten(frames) else 'ohne'))
        else:
            sag('  [%d] %s   leer' % (i, os.path.basename(pfad)))
    wahl = input('  Welche? (Enter = 1): ').strip() or '1'
    sag('  Gewählt: %s' % wahl)
    try:
        nr = int(wahl) - 1
        pfad, frames = dateien[nr], geladen[nr]
    except (ValueError, IndexError):
        sag('  Ungültige Wahl.')
        return None, None
    if not frames:
        sag('  Diese Aufnahme enthält keine Flugdaten.')
        return None, None
    return pfad, frames


# -----------------------------------------------------------------------------
# ABLAUF
# -----------------------------------------------------------------------------
def fliegen(pad, modus, stempel, frames=None):
    r = FlowRanger(pad)
    r.nullpunkt_messen()

    if modus == 'aufnahme':
        csv_pfad = os.path.join(HIER, 'aufnahme_%s.csv' % stempel)
        countdown = COUNTDOWN_AUFNAHME
        start_hoehe = START_HOEHE
        befehl = r.befehl_sticks
    else:
        csv_pfad = os.path.join(HIER, 'replay_%s.csv' % stempel)
        countdown = COUNTDOWN_REPLAY
        start_hoehe = frames[0][3]
        vorrat = iter(frames)

        def naechster_frame():
            return next(vorrat, None)

        befehl = naechster_frame

    cflib.crtp.init_drivers()
    sag('  Verbinde mit %s ...' % URI)
    grund = None
    datei = None
    try:
        with SyncCrazyflie(URI, cf=Crazyflie(
                rw_cache=os.path.join(HIER, 'cache'))) as scf:
            try:
                r.verbinden(scf.cf)
                if modus == 'replay':
                    if not mit_wegdaten(frames):
                        r.korr_grund = 'aus: Aufnahme ohne Wegdaten (vor 3.2)'
                    elif r.lg_pos is None:
                        r.korr_grund = 'aus: keine Wegdaten von der Drohne'
                    else:
                        r.korr_an = True
                        r.korr_grund = 'an'
                    sag('  Wegkorrektur: %s' % r.korr_grund)
                    if r.korr_an:
                        sag('  Drohne genau wie bei der Aufnahme hinstellen '
                            'und ausrichten.')
                r.startklar_machen(countdown)
                datei = open(csv_pfad, 'w', encoding='utf-8', newline='')
                schreiber = csv.writer(datei, delimiter=';')
                schreiber.writerow(CSV_KOPF)

                grund = r.abheben(start_hoehe)
                if grund is None:
                    r.luft_melden()
                    sag()
                    if modus == 'aufnahme':
                        sag('  Du steuerst. Alles wird aufgezeichnet. '
                            'B oder START = landen.')
                    else:
                        sag('  Replay läuft (%d Takte, %.1f s). '
                            'B oder START = landen.'
                            % (len(frames), len(frames) * TAKT))
                    grund = r.schleife(befehl, schreiber)
            except Abbruch as e:
                grund = 'vor dem Start abgebrochen: %s' % e, False
            except KeyboardInterrupt:
                grund = 'Strg+C', False
            except Exception as e:
                grund = 'Programmfehler: %s' % e, False
                for zeile in traceback.format_exc().splitlines():
                    sag('    ' + zeile)
            finally:
                # Egal wie die Schleife verlassen wurde: Ist sie in der
                # Luft, wird gelandet. Klappt nicht einmal das (zweites
                # Strg+C, Funk weg), gehen die Motoren aus.
                if grund:
                    sag()
                    sag('  Grund: %s' % grund[0])
                    if 'Hindernis' in grund[0] or 'Start' in grund[0]:
                        sag('  Alle Abstände: %s' % r.abstaende_text())
                try:
                    if r.in_luft:
                        r.landen(schnell=bool(grund and grund[1]))
                    elif r.cf is not None:
                        r.motoren_aus()
                except BaseException as e:
                    sag('  Landung unterbrochen (%s), Motoren aus.'
                        % (type(e).__name__))
                    r.motoren_aus()
                if datei is not None:
                    datei.close()
                for lg in (r.lg, r.lg_pos, r.lg_gas):
                    if lg is not None:
                        try:
                            lg.stop()
                        except Exception:
                            pass
    except Exception as e:
        sag('  Keine Verbindung zur Drohne: %s' % e)
        sag('  Ist sie eingeschaltet, steckt der Funkstick, ist der '
            'cfclient zu?')
        return 1

    # ------------------------------------------------ Zusammenfassung
    s = r.stat
    sag()
    sag('  ---------------- Zusammenfassung ----------------')
    sag('  Modus:             %s%s' % (modus, ' (MAXAKKU)' if MAX_AKKU else ''))
    sag('  Beendet weil:      %s' % (grund[0] if grund else '-'))
    sag('  Geflogen:          %.1f s (%d Takte)' % (s['dauer'], s['takte']))
    if s['takte']:
        sag('  Gebremst:          %d Takte (%.0f %%)'
            % (s['gebremst'], 100.0 * s['gebremst'] / s['takte']))
        sag('  An der Decke:      %d Takte' % s['decke'])
        sag('  Steigen gebremst:  %d Takte (Vorlauf %.2f m)'
            % (s['vorlauf'], VORLAUF))
        sag('  Möbel darunter:    %s'
            % ('max. %.2f m' % s['moebel_max'] if s['moebel_max'] > 0.005
               else 'keine erkannt'))
        if s['hoehe_weg']:
            sag('  Höhe verloren:     %d Takte, Fahrt dabei gestoppt'
                % s['hoehe_weg'])
        sag('  Kleinster Abstand: %s'
            % '   '.join('%s %s' % (wo, zahl(s['min'][n]))
                         for n, wo in SEITEN))
    if modus == 'replay':
        sag('  Wegkorrektur:      %s' % r.korr_grund)
        if s['weg_n']:
            sag('  Wegabweichung:     Mittel %.2f m, max. %.2f m, '
                'Richtung max. %.0f Grad'
                % (s['weg_summe'] / s['weg_n'], s['weg_max'], s['gier_max']))
        if s['ohne_pos']:
            sag('  Ohne Positionsdaten: %d Takte' % s['ohne_pos'])
    sag('  Akku:              %s V vor dem Start, %s V danach'
        % (zahl(r.akku_anfang), zahl(r.d.get('pm.vbat'))))
    if r.akku_tief is not None:
        sag('  Akku im Flug:      tiefster Wert %.2f V' % r.akku_tief)
    if r.akku_anfang and r.akku_schweben:
        mittel = sum(r.akku_schweben) / len(r.akku_schweben)
        sag('  Einbruch beim Schweben: %.2f V (%.2f V in Ruhe, %.2f V in den '
            'ersten 2 s), zum Vergleich mit dem neuen Akku'
            % (r.akku_anfang - mittel, r.akku_anfang, mittel))
    g = r.schwebegas()
    if g is not None:
        sag('  Schwebegas:        im Mittel %.0f %%, stärkster Motor %.0f %% '
            '(alter Akku 68-71 %% / 74-81 %%)' % g)
    if s['gas_max'] is not None:
        sag('  Gas im Flug:       stärkster Motor höchstens %.0f %%, '
            '%d Takte am Anschlag (ab %.0f %%)'
            % (s['gas_max'], s['gas_anschlag'], GAS_ANSCHLAG))
    if datei is not None and s['takte']:
        sag('  %s %s' % ('Aufnahme:' if modus == 'aufnahme' else 'Protokoll:',
                         csv_pfad))
    elif datei is not None:
        # Nichts geflogen: leere Datei nicht liegen lassen, sonst taucht
        # sie beim Replay als "leer" in der Liste auf.
        try:
            os.remove(csv_pfad)
        except OSError:
            pass
    return 0


def main():
    global MAX_AKKU
    stempel = datetime.now().strftime('%Y-%m-%d_%H%M%S')
    sag()
    sag('  Crazyflie Flow-Ranger: Aufnahme und Replay (Version 3.3)')
    sag('  %s' % datetime.now().strftime('%d.%m.%Y %H:%M'))
    sag()

    for arg in sys.argv[1:]:
        if arg.lower().strip('-()') == 'maxakku':
            MAX_AKKU = True
        else:
            sag('  Unbekannte Angabe "%s" wird ignoriert (erlaubt: maxakku).'
                % arg)
    if MAX_AKKU:
        sag('  *** MAXAKKU: keine Akkuprüfung. Sie fliegt, bis der Akku')
        sag('  *** sie nicht mehr trägt. Die Firmware schaltet unter 3,0 V')
        sag('  *** ab, dann FÄLLT sie. Tief fliegen!')
        sag()

    sag('  [1] Flug aufzeichnen (du steuerst, alles wird mitgeschrieben)')
    sag('  [2] Aufnahme nachfliegen')
    sag('  [3] Beenden')
    wahl = input('\n  Modus (1-3): ').strip()
    sag('  Gewählt: %s' % wahl)
    if wahl not in ('1', '2'):
        return 0
    modus = 'aufnahme' if wahl == '1' else 'replay'

    pygame.init()
    pygame.joystick.init()
    pad = None
    if pygame.joystick.get_count() > 0:
        pad = pygame.joystick.Joystick(0)
        pad.init()
        sag('  Controller: %s' % pad.get_name())
    elif modus == 'aufnahme':
        sag('  Kein Controller gefunden. Zum Aufzeichnen wird er gebraucht.')
        return 1
    else:
        sag('  Kein Controller. Abbrechen geht nur mit Strg+C.')

    frames = None
    if modus == 'replay':
        quelle, frames = aufnahme_waehlen()
        if not frames:
            return 1
        sag('  Quelle: %s' % quelle)

    bericht = os.path.join(HIER, 'flug_%s_%s.txt' % (modus, stempel))
    try:
        return fliegen(pad, modus, stempel, frames)
    finally:
        sag('  Bericht:  %s' % bericht)
        with open(bericht, 'w', encoding='utf-8') as f:
            f.write('\n'.join(_zeilen) + '\n')
        pygame.quit()


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('  Abgebrochen.')
        sys.exit(1)
