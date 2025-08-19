import discord
from discord.ext import commands, tasks
import json
import logging
from dotenv import load_dotenv
import asyncio
import time
from datetime import datetime, timedelta
import os
import random
import sqlite3
import hashlib
import secrets
import re
import aiohttp


# Caricamento configurazione
load_dotenv()
token = os.getenv('DISCORD_TOKEN')

# File per i dati
LABS_FILE = 'labs.json'
CRAFTING_FILE = 'crafting.json'
PACKAGING_FILE = 'packaging.json'

# File per i dati del sistema distribuzione
DISTRIBUTION_FILE = 'distribution.json'
PRICES_FILE = 'prices.json'
DEALERS_FILE = 'dealers.json'
SALES_FILE = 'sales.json'

# Configurazione logging
handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')

# Configurazione bot
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)
# Aggiungi questo evento subito dopo bot = commands.Bot(...)
@bot.event
async def on_command_completion(ctx):
    """Elimina automaticamente il messaggio del comando dopo l'esecuzione"""
    try:
        await ctx.message.delete()
    except:
        pass  # Ignora errori se il messaggio è già stato eliminato o il bot non ha permessi

# ========== SOSTANZE E RICETTE (LABORATORIO) ==========

SUBSTANCES = {
    "cocaina_media": {
        "name": "Cocaina (Taglio Medio)",
        "materials": {"cocaina_pura": 1, "solvente": 2},
        "base_time": 10,
        "base_output": 2,
        "min_lab_level": 1,
        "type": "taglio",
        "multiplier": 2,
        "quality": "media"
    },
    "cocaina_bassa": {
        "name": "Cocaina (Taglio Basso)",
        "materials": {"cocaina_pura": 1, "solvente": 2},
        "base_time": 10,
        "base_output": 4,
        "min_lab_level": 1,
        "type": "taglio",
        "multiplier": 4,
        "quality": "bassa"
    },
    "cocaina_rosa_media": {
        "name": "Cocaina Rosa (Taglio Medio)",
        "materials": {"cocaina_rosa_pura": 1, "solvente": 2},
        "base_time": 20,
        "base_output": 2,
        "min_lab_level": 3,
        "type": "taglio",
        "multiplier": 2,
        "quality": "media"
    },
    "cocaina_rosa_bassa": {
        "name": "Cocaina Rosa (Taglio Basso)",
        "materials": {"cocaina_rosa_pura": 1, "solvente": 2},
        "base_time": 20,
        "base_output": 4,
        "min_lab_level": 3,
        "type": "taglio",
        "multiplier": 4,
        "quality": "bassa"
    },
    "mdma": {
        "name": "MDMA",
        "materials": {"safrolo": 2, "acido_cloridrico": 1, "alluminio": 3},
        "base_time": 36000,
        "base_output": 1,
        "min_lab_level": 2,
        "type": "produzione"
    },
    "metanfetamina": {
        "name": "Metanfetamina",
        "materials": {"pseudoefedrina": 5, "litio": 2, "ammoniaca": 1},
        "base_time": 7200,
        "base_output": 1,
        "min_lab_level": 4,
        "type": "produzione"
    }
}

PACKAGING_SUBSTANCES = {
    "hashish": {
        "name": "Hashish",
        "base_time": 5,
        "packages": {
            "100g": {"output": 10, "bustine": 2, "time_multiplier": 1},
            "10g": {"output": 100, "bustine": 5, "time_multiplier": 0.8},
            "1g": {"output": 1000, "bustine": 10, "time_multiplier": 0.6}
        }
    },
    "marijuana": {
        "name": "Marijuana",
        "base_time": 5,
        "packages": {
            "100g": {"output": 10, "bustine": 2, "time_multiplier": 1},
            "10g": {"output": 100, "bustine": 5, "time_multiplier": 0.8},
            "1g": {"output": 1000, "bustine": 10, "time_multiplier": 0.6}
        }
    },
    "cocaina": {
        "name": "Cocaina",
        "base_time": 8,
        "packages": {
            "100g": {"output": 10, "bustine": 2, "time_multiplier": 1},
            "10g": {"output": 100, "bustine": 5, "time_multiplier": 0.8},
            "1g": {"output": 1000, "bustine": 10, "time_multiplier": 0.6}
        }
    },
    "crack": {
        "name": "Crack",
        "base_time": 6,
        "packages": {
            "100g": {"output": 10, "bustine": 2, "time_multiplier": 1},
            "10g": {"output": 100, "bustine": 5, "time_multiplier": 0.8},
            "1g": {"output": 1000, "bustine": 10, "time_multiplier": 0.6}
        }
    },
    "cocaina_rosa": {
        "name": "Cocaina Rosa",
        "base_time": 10,
        "packages": {
            "100g": {"output": 10, "bustine": 2, "time_multiplier": 1},
            "10g": {"output": 100, "bustine": 5, "time_multiplier": 0.8},
            "1g": {"output": 1000, "bustine": 10, "time_multiplier": 0.6}
        }
    },
    "eroina": {
        "name": "Eroina",
        "base_time": 12,
        "packages": {
            "100g": {"output": 10, "bustine": 2, "time_multiplier": 1},
            "10g": {"output": 100, "bustine": 5, "time_multiplier": 0.8},
            "1g": {"output": 1000, "bustine": 10, "time_multiplier": 0.6}
        }
    },
    "mdma": {
        "name": "MDMA",
        "base_time": 8,
        "packages": {
            "100g": {"output": 10, "bustine": 2, "time_multiplier": 1},
            "10g": {"output": 100, "bustine": 5, "time_multiplier": 0.8},
            "1g": {"output": 1000, "bustine": 10, "time_multiplier": 0.6}
        }
    },
    "metanfetamina": {
        "name": "Metanfetamina",
        "base_time": 10,
        "packages": {
            "100g": {"output": 10, "bustine": 2, "time_multiplier": 1},
            "10g": {"output": 100, "bustine": 5, "time_multiplier": 0.8},
            "1g": {"output": 1000, "bustine": 10, "time_multiplier": 0.6}
        }
    }
}

# ========== CONFIGURAZIONE SISTEMA DISTRIBUZIONE DROGA ==========

# Sostanze disponibili per la vendita
SELLABLE_SUBSTANCES = {
    "hashish": {
        "name": "Hashish",
        "base_price": 15,  # €/g
        "min_price": 8,
        "max_price": 25,
        "volatility": 0.15,  # Quanto varia il prezzo
        "demand_factor": 1.0,
        "emoji": "🟫"
    },
    "marijuana": {
        "name": "Marijuana",
        "base_price": 12,
        "min_price": 6,
        "max_price": 20,
        "volatility": 0.12,
        "demand_factor": 1.2,
        "emoji": "🌿"
    },
    "cocaina": {
        "name": "Cocaina",
        "base_price": 80,
        "min_price": 50,
        "max_price": 120,
        "volatility": 0.25,
        "demand_factor": 0.8,
        "emoji": "❄️"
    },
    "crack": {
        "name": "Crack",
        "base_price": 25,
        "min_price": 15,
        "max_price": 40,
        "volatility": 0.20,
        "demand_factor": 1.1,
        "emoji": "💎"
    },
    "cocaina_rosa": {
        "name": "Cocaina Rosa",
        "base_price": 150,
        "min_price": 100,
        "max_price": 220,
        "volatility": 0.30,
        "demand_factor": 0.5,
        "emoji": "🌸"
    },
    "eroina": {
        "name": "Eroina",
        "base_price": 200,
        "min_price": 120,
        "max_price": 300,
        "volatility": 0.35,
        "demand_factor": 0.4,
        "emoji": "💉"
    },
    "mdma": {
        "name": "MDMA",
        "base_price": 45,
        "min_price": 25,
        "max_price": 70,
        "volatility": 0.18,
        "demand_factor": 0.9,
        "emoji": "💊"
    },
    "metanfetamina": {
        "name": "Metanfetamina",
        "base_price": 120,
        "min_price": 80,
        "max_price": 180,
        "volatility": 0.28,
        "demand_factor": 0.6,
        "emoji": "🧪"
    }
}

# Tipi di locali per vendita all'ingrosso
VENUE_TYPES = {
    "nightclub": {
        "name": "Nightclub",
        "emoji": "🕺",
        "preferred_substances": ["mdma", "cocaina", "cocaina_rosa"],
        "volume_multiplier": 2.0,
        "price_modifier": 0.85,  # Comprano a prezzo ridotto
        "min_order": 50,  # grammi
        "max_order": 500
    },
    "bar": {
        "name": "Bar",
        "emoji": "🍻",
        "preferred_substances": ["cocaina", "marijuana", "hashish"],
        "volume_multiplier": 1.2,
        "price_modifier": 0.90,
        "min_order": 20,
        "max_order": 200
    },
    "strip_club": {
        "name": "Strip Club",
        "emoji": "💃",
        "preferred_substances": ["cocaina", "crack", "eroina"],
        "volume_multiplier": 1.5,
        "price_modifier": 0.88,
        "min_order": 30,
        "max_order": 300
    },
    "casino": {
        "name": "Casinò",
        "emoji": "🎰",
        "preferred_substances": ["cocaina_rosa", "mdma", "metanfetamina"],
        "volume_multiplier": 1.8,
        "price_modifier": 0.82,
        "min_order": 40,
        "max_order": 400
    },
    "hotel": {
        "name": "Hotel di Lusso",
        "emoji": "🏨",
        "preferred_substances": ["cocaina_rosa", "eroina", "cocaina"],
        "volume_multiplier": 1.3,
        "price_modifier": 0.87,
        "min_order": 25,
        "max_order": 250
    }
}

# Nomi casuali per NPC
NPC_NAMES = [
    "Marco 'Il Gatto' Rossi", "Luca 'Snake' Bianchi", "Tony 'Flash' Verdi",
    "Dario 'King' Neri", "Sandro 'Wolf' Russo", "Fabio 'Ace' Romano",
    "Andrea 'Ghost' Moretti", "Simone 'Blade' Ferrari", "Paolo 'Ice' Costa",
    "Matteo 'Storm' Ricci", "Davide 'Fire' Greco", "Lorenzo 'Dark' Leone"
]

# ========== VARIABILI GLOBALI ==========
active_thefts = {}

# ========== FUNZIONI DI UTILITÀ ==========

def load_data(filename):
    """Carica i dati dal file JSON"""
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            print(f"Errore nel caricamento di {filename}, creando nuovo file...")
            return {}
    return {}

def save_data(filename, data):
    """Salva i dati nel file JSON"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Errore nel salvataggio di {filename}: {e}")

def get_labs():
    return load_data(LABS_FILE)

def save_labs(labs):
    save_data(LABS_FILE, labs)

def get_crafting():
    return load_data(CRAFTING_FILE)

def save_crafting(crafting):
    save_data(CRAFTING_FILE, crafting)

def get_packaging():
    return load_data(PACKAGING_FILE)

def save_packaging(packaging):
    save_data(PACKAGING_FILE, packaging)

def get_available_substances(lab_level):
    """Restituisce le sostanze disponibili per il livello del laboratorio"""
    available = {}
    for substance_key, substance_data in SUBSTANCES.items():
        if lab_level >= substance_data["min_lab_level"]:
            available[substance_key] = substance_data
    return available

# ========== FUNZIONI DISTRIBUZIONE DROGA ==========

def load_distribution_data(filename):
    """Carica i dati dal file JSON"""
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {}
    return {}

def save_distribution_data(filename, data):
    """Salva i dati nel file JSON"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Errore nel salvataggio di {filename}: {e}")

def get_current_prices():
    """Ottiene i prezzi correnti"""
    prices = load_distribution_data(PRICES_FILE)
    if not prices:
        # Inizializza con prezzi base
        prices = {substance: data["base_price"] for substance, data in SELLABLE_SUBSTANCES.items()}
        save_distribution_data(PRICES_FILE, prices)
    return prices

def get_dealers():
    """Ottiene i dealer attivi"""
    return load_distribution_data(DEALERS_FILE)

def save_dealers(dealers):
    """Salva i dealer"""
    save_distribution_data(DEALERS_FILE, dealers)

def get_sales_data():
    """Ottiene i dati delle vendite"""
    return load_distribution_data(SALES_FILE)

def save_sales_data(sales):
    """Salva i dati delle vendite"""
    save_distribution_data(SALES_FILE, sales)

def calculate_price_change(substance, volume_sold_hour):
    """Calcola il cambio di prezzo basato sul volume venduto"""
    substance_data = SELLABLE_SUBSTANCES[substance]
    base_demand = substance_data["demand_factor"] * 100  # Domanda base per ora
    
    # Se vendite > domanda, prezzo scende. Se vendite < domanda, prezzo sale
    demand_ratio = volume_sold_hour / base_demand if base_demand > 0 else 0
    
    # Calcola variazione percentuale
    if demand_ratio > 1.2:  # Vendite molto alte
        change = -substance_data["volatility"] * 1.5
    elif demand_ratio > 1.0:  # Vendite moderate
        change = -substance_data["volatility"] * 0.8
    elif demand_ratio < 0.3:  # Vendite molto basse
        change = substance_data["volatility"] * 1.2
    elif demand_ratio < 0.7:  # Vendite basse
        change = substance_data["volatility"] * 0.6
    else:  # Vendite normali
        change = random.uniform(-0.05, 0.05)  # Variazione casuale minima
    
    return change

def update_prices():
    """Aggiorna i prezzi di tutte le sostanze"""
    prices = get_current_prices()
    sales_data = get_sales_data()
    current_hour = int(time.time() // 3600)
    
    for substance in SELLABLE_SUBSTANCES:
        # Ottieni vendite dell'ultima ora
        substance_sales = sales_data.get(substance, {})
        hour_sales = substance_sales.get(str(current_hour - 1), 0)
        
        # Calcola cambio prezzo
        price_change = calculate_price_change(substance, hour_sales)
        new_price = prices[substance] * (1 + price_change)
        
        # Applica limiti min/max
        min_price = SELLABLE_SUBSTANCES[substance]["min_price"]
        max_price = SELLABLE_SUBSTANCES[substance]["max_price"]
        new_price = max(min_price, min(max_price, new_price))
        
        prices[substance] = round(new_price, 2)
    
    save_distribution_data(PRICES_FILE, prices)
    return prices
# ========== SISTEMA FORNITORI ARMI ==========

# File per i dati fornitori armi
WEAPON_SUPPLIERS_FILE = 'weapon_suppliers.json'
WEAPON_REPUTATION_FILE = 'weapon_reputation.json'
WEAPON_ORDERS_FILE = 'weapon_orders.json'

# ID del ruolo richiesto per accedere ai fornitori di armi (modifica qui il tuo ID)
WEAPON_SUPPLIER_ROLE_ID = None  # Imposta qui l'ID del ruolo o lascia None per disabilitare il controllo

# Location militari e depositi per fornitori armi
WEAPON_LOCATIONS = {
    "zancudo_base": {
        "name": "Fort Zancudo - Hangar Segreto",
        "description": "Base militare - Hangar nascosto con accesso limitato",
        "risk_level": "Estremo",
        "emoji": "🎖️"
    },
    "prison_contact": {
        "name": "Bolingbroke Penitentiary - Contatto Interno",
        "description": "Contatto all'interno del penitenziario statale",
        "risk_level": "Alto",
        "emoji": "🏢"
    },
    "desert_bunker": {
        "name": "Bunker del Deserto",
        "description": "Bunker abbandonato nelle montagne del deserto",
        "risk_level": "Medio",
        "emoji": "🏜️"
    },
    "docks_warehouse": {
        "name": "Magazzino Porto - Settore Industriale",
        "description": "Magazzino nei docks con container modificati",
        "risk_level": "Alto",
        "emoji": "📦"
    },
    "sandy_shores_bar": {
        "name": "Yellow Jack Inn - Sandy Shores",
        "description": "Bar nel deserto con deposito sotterraneo",
        "risk_level": "Basso",
        "emoji": "🍺"
    },
    "vinewood_hills": {
        "name": "Villa Vinewood Hills",
        "description": "Villa privata nelle colline - Cliente VIP",
        "risk_level": "Medio",
        "emoji": "🏔️"
    },
    "underground_tunnel": {
        "name": "Tunnel Metropolitana",
        "description": "Tunnel abbandonato della metropolitana",
        "risk_level": "Alto",
        "emoji": "🚇"
    },
    "yacht_marina": {
        "name": "Marina - Yacht Privato",
        "description": "Yacht di lusso ormeggiato al porto turistico",
        "risk_level": "Basso",
        "emoji": "🛥️"
    }
}

# Categorie di armi realistiche da GTA Online
WEAPON_CATEGORIES = {
    "pistole": {
        "name": "Pistole",
        "emoji": "🔫",
        "description": "Armi da fuoco compatte e discrete"
    },
    "smg": {
        "name": "Mitra/SMG",
        "emoji": "💥",
        "description": "Armi automatiche compatte ad alta cadenza"
    },
    "fucili_assalto": {
        "name": "Fucili d'Assalto",
        "emoji": "🎯",
        "description": "Armi da combattimento militari"
    },
    "fucili_precisione": {
        "name": "Fucili di Precisione",
        "emoji": "🎪",
        "description": "Armi da cecchino ad alta precisione"
    },
    "shotgun": {
        "name": "Fucili a Pompa",
        "emoji": "💣",
        "description": "Armi a corta distanza ad alto danno"
    },
    "lmg": {
        "name": "Mitragliatrici Leggere",
        "emoji": "⚡",
        "description": "Armi automatiche pesanti"
    },
    "corpo_a_corpo": {
        "name": "Armi Corpo a Corpo",
        "emoji": "⚔️",
        "description": "Armi bianche e contundenti"
    }
}

# Database completo armi GTA Online (realistiche)
WEAPONS_DATABASE = {
    # PISTOLE
    "pistol": {
        "name": "Pistola",
        "category": "pistole",
        "base_price": 125000,  # €125k
        "min_reputation": 0,
        "description": "Pistola standard della polizia. Affidabile e discreta.",
        "caliber": "9mm"
    },
    "pistol_mk2": {
        "name": "Pistola Mk II",
        "category": "pistole",
        "base_price": 180000,
        "min_reputation": 50,
        "description": "Versione migliorata con rail tattici e customizzazioni.",
        "caliber": "9mm"
    },
    "combat_pistol": {
        "name": "Pistola da Combattimento",
        "category": "pistole",
        "base_price": 165000,
        "min_reputation": 25,
        "description": "Pistola militare con caricatore esteso.",
        "caliber": "9mm"
    },
    "ap_pistol": {
        "name": "Pistola Automatica",
        "category": "pistole",
        "base_price": 220000,
        "min_reputation": 75,
        "description": "Pistola automatica ad alta cadenza di fuoco.",
        "caliber": "9mm"
    },
    "stun_gun": {
        "name": "Taser",
        "category": "pistole",
        "base_price": 85000,
        "min_reputation": 0,
        "description": "Arma non letale per neutralizzare target.",
        "caliber": "Elettrico"
    },
    "pistol50": {
        "name": "Pistola .50",
        "category": "pistole",
        "base_price": 295000,
        "min_reputation": 100,
        "description": "Pistola ad alto calibro con potenza devastante.",
        "caliber": ".50 AE"
    },
    "snspistol": {
        "name": "SNS Pistol",
        "category": "pistole",
        "base_price": 95000,
        "min_reputation": 0,
        "description": "Pistola compatta facilmente occultabile.",
        "caliber": ".380"
    },
    "heavy_pistol": {
        "name": "Pistola Pesante",
        "category": "pistole",
        "base_price": 210000,
        "min_reputation": 60,
        "description": "Pistola robusta per situazioni intense.",
        "caliber": ".45 ACP"
    },
    "vintage_pistol": {
        "name": "Pistola Vintage",
        "category": "pistole",
        "base_price": 140000,
        "min_reputation": 30,
        "description": "Pistola d'epoca ancora efficace.",
        "caliber": ".45 ACP"
    },
    "ceramic_pistol": {
        "name": "Pistola Ceramica",
        "category": "pistole",
        "base_price": 450000,
        "min_reputation": 200,
        "description": "Arma sperimentale non rilevabile dai metal detector.",
        "caliber": "9mm"
    },

    # SMG / MITRA
    "micro_smg": {
        "name": "Micro SMG",
        "category": "smg",
        "base_price": 320000,
        "min_reputation": 50,
        "description": "Mitra compatto per azioni urbane.",
        "caliber": "9mm"
    },
    "smg": {
        "name": "SMG",
        "category": "smg",
        "base_price": 380000,
        "min_reputation": 75,
        "description": "Mitra standard delle forze speciali.",
        "caliber": "9mm"
    },
    "smg_mk2": {
        "name": "SMG Mk II",
        "category": "smg",
        "base_price": 520000,
        "min_reputation": 125,
        "description": "Mitra di nuova generazione con modifiche tattiche.",
        "caliber": "9mm"
    },
    "assault_smg": {
        "name": "Assault SMG",
        "category": "smg",
        "base_price": 465000,
        "min_reputation": 100,
        "description": "Mitra d'assalto per combattimento intenso.",
        "caliber": ".45 ACP"
    },
    "combat_pdw": {
        "name": "Combat PDW",
        "category": "smg",
        "base_price": 410000,
        "min_reputation": 85,
        "description": "Arma personale di difesa compatta.",
        "caliber": "9mm"
    },
    "machine_pistol": {
        "name": "Machine Pistol",
        "category": "smg",
        "base_price": 285000,
        "min_reputation": 40,
        "description": "Pistola automatica modificata.",
        "caliber": "9mm"
    },

    # FUCILI D'ASSALTO
    "assault_rifle": {
        "name": "Fucile d'Assalto",
        "category": "fucili_assalto",
        "base_price": 680000,
        "min_reputation": 100,
        "description": "Fucile militare standard, versatile e affidabile.",
        "caliber": "5.56mm"
    },
    "assault_rifle_mk2": {
        "name": "Fucile d'Assalto Mk II",
        "category": "fucili_assalto",
        "base_price": 950000,
        "min_reputation": 200,
        "description": "Versione moderna con sistemi di mira avanzati.",
        "caliber": "5.56mm"
    },
    "carbine_rifle": {
        "name": "Carabina",
        "category": "fucili_assalto",
        "base_price": 750000,
        "min_reputation": 125,
        "description": "Carabina tattica per operazioni speciali.",
        "caliber": "5.56mm"
    },
    "carbine_rifle_mk2": {
        "name": "Carabina Mk II",
        "category": "fucili_assalto",
        "base_price": 1080000,
        "min_reputation": 250,
        "description": "Carabina di ultima generazione.",
        "caliber": "5.56mm"
    },
    "advanced_rifle": {
        "name": "Fucile Avanzato",
        "category": "fucili_assalto",
        "base_price": 820000,
        "min_reputation": 150,
        "description": "Fucile con tecnologia militare avanzata.",
        "caliber": "5.56mm"
    },
    "special_carbine": {
        "name": "Carabina Speciale",
        "category": "fucili_assalto",
        "base_price": 890000,
        "min_reputation": 175,
        "description": "Carabina delle forze speciali.",
        "caliber": "5.56mm"
    },
    "special_carbine_mk2": {
        "name": "Carabina Speciale Mk II",
        "category": "fucili_assalto",
        "base_price": 1150000,
        "min_reputation": 275,
        "description": "Versione migliorata per operazioni elite.",
        "caliber": "5.56mm"
    },
    "bullpup_rifle": {
        "name": "Bullpup Rifle",
        "category": "fucili_assalto",
        "base_price": 720000,
        "min_reputation": 135,
        "description": "Fucile compatto con design bullpup.",
        "caliber": "5.56mm"
    },
    "bullpup_rifle_mk2": {
        "name": "Bullpup Rifle Mk II",
        "category": "fucili_assalto",
        "base_price": 980000,
        "min_reputation": 225,
        "description": "Versione potenziata del design bullpup.",
        "caliber": "5.56mm"
    },
    "compact_rifle": {
        "name": "Fucile Compatto",
        "category": "fucili_assalto",
        "base_price": 580000,
        "min_reputation": 90,
        "description": "Fucile ridotto per ambienti ristretti.",
        "caliber": "5.56mm"
    },

    # FUCILI DI PRECISIONE
    "sniper_rifle": {
        "name": "Fucile da Cecchino",
        "category": "fucili_precisione",
        "base_price": 1250000,
        "min_reputation": 200,
        "description": "Fucile di precisione per eliminazioni a lunga distanza.",
        "caliber": ".338"
    },
    "heavy_sniper": {
        "name": "Cecchino Pesante",
        "category": "fucili_precisione",
        "base_price": 1850000,
        "min_reputation": 300,
        "description": "Fucile anti-materiale ad altissima potenza.",
        "caliber": ".50 BMG"
    },
    "heavy_sniper_mk2": {
        "name": "Cecchino Pesante Mk II",
        "category": "fucili_precisione",
        "base_price": 2450000,
        "min_reputation": 400,
        "description": "Cecchino militare di ultima generazione.",
        "caliber": ".50 BMG"
    },
    "marksman_rifle": {
        "name": "Fucile del Tiratore",
        "category": "fucili_precisione",
        "base_price": 980000,
        "min_reputation": 150,
        "description": "Fucile semi-automatico di precisione.",
        "caliber": "7.62mm"
    },
    "marksman_rifle_mk2": {
        "name": "Fucile del Tiratore Mk II",
        "category": "fucili_precisione",
        "base_price": 1350000,
        "min_reputation": 225,
        "description": "Versione migliorata per tiratori esperti.",
        "caliber": "7.62mm"
    },

    # SHOTGUN
    "pump_shotgun": {
        "name": "Fucile a Pompa",
        "category": "shotgun",
        "base_price": 420000,
        "min_reputation": 75,
        "description": "Shotgun classico devastante a corta distanza.",
        "caliber": "12 Gauge"
    },
    "pump_shotgun_mk2": {
        "name": "Fucile a Pompa Mk II",
        "category": "shotgun",
        "base_price": 580000,
        "min_reputation": 125,
        "description": "Pompa modernizzato con accessori tattici.",
        "caliber": "12 Gauge"
    },
    "sawed_off_shotgun": {
        "name": "Lupara",
        "category": "shotgun",
        "base_price": 380000,
        "min_reputation": 50,
        "description": "Shotgun a canne mozze facilmente occultabile.",
        "caliber": "12 Gauge"
    },
    "assault_shotgun": {
        "name": "Shotgun d'Assalto",
        "category": "shotgun",
        "base_price": 650000,
        "min_reputation": 150,
        "description": "Shotgun automatico per combattimento urbano.",
        "caliber": "12 Gauge"
    },
    "bullpup_shotgun": {
        "name": "Bullpup Shotgun",
        "category": "shotgun",
        "base_price": 720000,
        "min_reputation": 175,
        "description": "Shotgun con design compatto bullpup.",
        "caliber": "12 Gauge"
    },
    "musket": {
        "name": "Moschetto",
        "category": "shotgun",
        "base_price": 180000,
        "min_reputation": 25,
        "description": "Arma d'epoca ancora letale.",
        "caliber": ".75"
    },
    "heavy_shotgun": {
        "name": "Shotgun Pesante",
        "category": "shotgun",
        "base_price": 550000,
        "min_reputation": 100,
        "description": "Shotgun robusto per situazioni estreme.",
        "caliber": "12 Gauge"
    },
    "double_barrel_shotgun": {
        "name": "Doppietta",
        "category": "shotgun",
        "base_price": 320000,
        "min_reputation": 40,
        "description": "Shotgun a due canne tradizionale.",
        "caliber": "12 Gauge"
    },
    "sweeper_shotgun": {
        "name": "Sweeper Shotgun",
        "category": "shotgun",
        "base_price": 780000,
        "min_reputation": 200,
        "description": "Shotgun automatico ad alta cadenza.",
        "caliber": "12 Gauge"
    },

    # LMG - MITRAGLIATRICI LEGGERE
    "mg": {
        "name": "Mitragliatrice",
        "category": "lmg",
        "base_price": 1380000,
        "min_reputation": 250,
        "description": "Mitragliatrice pesante per supporto di fuoco.",
        "caliber": "7.62mm"
    },
    "combat_mg": {
        "name": "Mitragliatrice da Combattimento",
        "category": "lmg",
        "base_price": 1650000,
        "min_reputation": 300,
        "description": "MG militare per soppressione area.",
        "caliber": "7.62mm"
    },
    "combat_mg_mk2": {
        "name": "Mitragliatrice da Combattimento Mk II",
        "category": "lmg",
        "base_price": 2180000,
        "min_reputation": 400,
        "description": "MG di nuova generazione con potenza superiore.",
        "caliber": "7.62mm"
    },
    "gusenberg_sweeper": {
        "name": "Gusenberg Sweeper",
        "category": "lmg",
        "base_price": 850000,
        "min_reputation": 175,
        "description": "Mitra pesante in stile anni '20.",
        "caliber": ".45 ACP"
    },

    # ARMI CORPO A CORPO
    "knife": {
        "name": "Coltello",
        "category": "corpo_a_corpo",
        "base_price": 15000,
        "min_reputation": 0,
        "description": "Coltello tattico affilato e silenzioso.",
        "caliber": "N/A"
    },
    "nightstick": {
        "name": "Manganello",
        "category": "corpo_a_corpo",
        "base_price": 8000,
        "min_reputation": 0,
        "description": "Manganello delle forze dell'ordine.",
        "caliber": "N/A"
    },
    "hammer": {
        "name": "Martello",
        "category": "corpo_a_corpo",
        "base_price": 12000,
        "min_reputation": 0,
        "description": "Martello da lavoro riconvertito.",
        "caliber": "N/A"
    },
    "bat": {
        "name": "Mazza da Baseball",
        "category": "corpo_a_corpo",
        "base_price": 18000,
        "min_reputation": 0,
        "description": "Mazza di legno classica americana.",
        "caliber": "N/A"
    },
    "crowbar": {
        "name": "Piede di Porco",
        "category": "corpo_a_corpo",
        "base_price": 14000,
        "min_reputation": 0,
        "description": "Strumento multiuso improvvisato come arma.",
        "caliber": "N/A"
    },
    "golf_club": {
        "name": "Mazza da Golf",
        "category": "corpo_a_corpo",
        "base_price": 25000,
        "min_reputation": 0,
        "description": "Mazza da golf in acciaio pesante.",
        "caliber": "N/A"
    },
    "bottle": {
        "name": "Bottiglia Rotta",
        "category": "corpo_a_corpo",
        "base_price": 5000,
        "min_reputation": 0,
        "description": "Bottiglia improvvisata come arma tagliente.",
        "caliber": "N/A"
    },
    "dagger": {
        "name": "Pugnale",
        "category": "corpo_a_corpo",
        "base_price": 35000,
        "min_reputation": 25,
        "description": "Pugnale cerimoniale affilato.",
        "caliber": "N/A"
    },
    "hatchet": {
        "name": "Accetta",
        "category": "corpo_a_corpo",
        "base_price": 28000,
        "min_reputation": 15,
        "description": "Accetta da boscaiolo pesante e letale.",
        "caliber": "N/A"
    },
    "machete": {
        "name": "Machete",
        "category": "corpo_a_corpo",
        "base_price": 42000,
        "min_reputation": 30,
        "description": "Machete della giungla lungo e tagliente.",
        "caliber": "N/A"
    },
    "switchblade": {
        "name": "Coltello a Serramanico",
        "category": "corpo_a_corpo",
        "base_price": 22000,
        "min_reputation": 10,
        "description": "Coltello compatto a scatto automatico.",
        "caliber": "N/A"
    },
    "battle_axe": {
        "name": "Ascia da Guerra",
        "category": "corpo_a_corpo",
        "base_price": 65000,
        "min_reputation": 50,
        "description": "Ascia medievale riforgiata per combattimento moderno.",
        "caliber": "N/A"
    },
    "pool_cue": {
        "name": "Stecca da Biliardo",
        "category": "corpo_a_corpo",
        "base_price": 16000,
        "min_reputation": 0,
        "description": "Stecca da biliardo in legno massello.",
        "caliber": "N/A"
    },
    "wrench": {
        "name": "Chiave Inglese",
        "category": "corpo_a_corpo",
        "base_price": 11000,
        "min_reputation": 0,
        "description": "Chiave inglese pesante da meccanico.",
        "caliber": "N/A"
    },
    "stone_hatchet": {
        "name": "Accetta di Pietra",
        "category": "corpo_a_corpo",
        "base_price": 45000,
        "min_reputation": 35,
        "description": "Accetta primitiva ma estremamente efficace.",
        "caliber": "N/A"
    }
}

# Configurazione fornitori armi
WEAPON_SUPPLIERS_CONFIG = {
    "contatti_strada": {
        "name": "Contatti di Strada",
        "emoji": "🏠",
        "description": "Piccoli spacciatori con accesso limitato ad armi da strada",
        "min_reputation": 0,
        "max_value_per_order": 500000,  # €500k max per ordine
        "location": "sandy_shores_bar",
        "specialties": ["corpo_a_corpo", "pistole"],
        "price_modifier": 0.95,  # 5% sconto rispetto al prezzo base
        "price_volatility": 0.10,
        "reputation_bonuses": {
            50: {"max_value": 750000, "discount": 0.03},
            100: {"max_value": 1000000, "discount": 0.05},
            200: {"max_value": 1500000, "discount": 0.08},
            400: {"max_value": 2000000, "discount": 0.12}
        }
    },
    "veterani_guerra": {
        "name": "Veterani di Guerra",
        "emoji": "🎖️",
        "description": "Ex-militari con accesso a equipaggiamento bellico standard",
        "min_reputation": 50,
        "max_value_per_order": 800000,
        "location": "desert_bunker",
        "specialties": ["fucili_assalto", "shotgun"],
        "price_modifier": 0.92,
        "price_volatility": 0.12,
        "reputation_bonuses": {
            100: {"max_value": 1200000, "discount": 0.03},
            200: {"max_value": 1800000, "discount": 0.06},
            400: {"max_value": 2500000, "discount": 0.10},
            800: {"max_value": 3500000, "discount": 0.15}
        }
    },
    "mercenari_internazionali": {
        "name": "Mercenari Internazionali",
        "emoji": "🌍",
        "description": "Rete globale di mercenari con arsenali diversificati",
        "min_reputation": 100,
        "max_value_per_order": 1200000,
        "location": "yacht_marina",
        "specialties": ["smg", "fucili_assalto", "fucili_precisione"],
        "price_modifier": 0.88,
        "price_volatility": 0.15,
        "reputation_bonuses": {
            200: {"max_value": 1800000, "discount": 0.04},
            400: {"max_value": 2800000, "discount": 0.08},
            800: {"max_value": 4000000, "discount": 0.12},
            1500: {"max_value": 6000000, "discount": 0.18}
        }
    },
    "cartello_messicano": {
        "name": "Cartello Messicano",
        "emoji": "🇲🇽",
        "description": "Cartello con arsenale militare pesante e armi automatiche",
        "min_reputation": 150,
        "max_value_per_order": 1500000,
        "location": "docks_warehouse",
        "specialties": ["lmg", "shotgun", "smg"],
        "price_modifier": 0.85,
        "price_volatility": 0.18,
        "reputation_bonuses": {
            300: {"max_value": 2200000, "discount": 0.04},
            600: {"max_value": 3500000, "discount": 0.08},
            1000: {"max_value": 5000000, "discount": 0.13},
            2000: {"max_value": 8000000, "discount": 0.20}
        }
    },
    "broker_elite": {
        "name": "Broker d'Armi Elite",
        "emoji": "💼",
        "description": "Broker esclusivo con accesso a tecnologia militare avanzata",
        "min_reputation": 200,
        "max_value_per_order": 2000000,
        "location": "vinewood_hills",
        "specialties": ["fucili_precisione", "lmg"],
        "price_modifier": 0.82,
        "price_volatility": 0.20,
        "reputation_bonuses": {
            400: {"max_value": 3000000, "discount": 0.05},
            800: {"max_value": 4500000, "discount": 0.10},
            1500: {"max_value": 6500000, "discount": 0.15},
            2500: {"max_value": 15000000, "discount": 0.18},
            4000: {"max_value": 25000000, "discount": 0.25}
        }
    },
    "military_insider": {
        "name": "Insider Militare",
        "emoji": "🔒",
        "description": "Contatto interno alle forze armate con armi classificate",
        "min_reputation": 300,
        "max_value_per_order": 3000000,
        "location": "zancudo_base",
        "specialties": ["fucili_precisione", "lmg", "fucili_assalto"],
        "price_modifier": 0.78,
        "price_volatility": 0.25,
        "reputation_bonuses": {
            500: {"max_value": 4000000, "discount": 0.05},
            1000: {"max_value": 6000000, "discount": 0.10},
            2000: {"max_value": 8500000, "discount": 0.16},
            3500: {"max_value": 15000000, "discount": 0.25}
        }
    },
    "network_underground": {
        "name": "Network Underground",
        "emoji": "🕳️",
        "description": "Rete clandestina con accesso a prototipi e armi sperimentali",
        "min_reputation": 400,
        "max_value_per_order": 5000000,
        "location": "underground_tunnel",
        "specialties": ["tutto"],  # Accesso a tutte le categorie
        "price_modifier": 0.75,
        "price_volatility": 0.30,
        "reputation_bonuses": {
            700: {"max_value": 7000000, "discount": 0.06},
            1500: {"max_value": 10000000, "discount": 0.12},
            2500: {"max_value": 15000000, "discount": 0.20},
            4000: {"max_value": 25000000, "discount": 0.28}
        }
    }
}


# ========== FUNZIONI FORNITORI ARMI ==========

def get_weapon_supplier_data():
    """Ottiene i dati dei fornitori armi"""
    return load_distribution_data(WEAPON_SUPPLIERS_FILE)


def save_weapon_supplier_data(data):
    """Salva i dati dei fornitori armi"""
    save_distribution_data(WEAPON_SUPPLIERS_FILE, data)


def get_weapon_supplier_reputation():
    """Ottiene la reputazione con i fornitori armi"""
    return load_distribution_data(WEAPON_REPUTATION_FILE)


def save_weapon_supplier_reputation(data):
    """Salva la reputazione con i fornitori armi"""
    save_distribution_data(WEAPON_REPUTATION_FILE, data)


def get_weapon_supplier_orders():
    """Ottiene gli ordini armi attivi"""
    return load_distribution_data(WEAPON_ORDERS_FILE)


def save_weapon_supplier_orders(data):
    """Salva gli ordini armi attivi"""
    save_distribution_data(WEAPON_ORDERS_FILE, data)


def calculate_weapon_price(supplier_id, weapon_id, user_reputation=0):
    """Calcola il prezzo attuale di un'arma da un fornitore"""
    if weapon_id not in WEAPONS_DATABASE:
        return 0

    supplier = WEAPON_SUPPLIERS_CONFIG[supplier_id]
    weapon = WEAPONS_DATABASE[weapon_id]
    base_price = weapon["base_price"]

    # Modifica prezzo del fornitore
    current_price = base_price * supplier["price_modifier"]

    # Volatilità del prezzo (±volatility%)
    volatility = supplier["price_volatility"]
    price_variation = random.uniform(1 - volatility, 1 + volatility)
    current_price *= price_variation

    # Sconto per reputazione
    discount = 0
    for rep_threshold, bonus in supplier["reputation_bonuses"].items():
        if user_reputation >= rep_threshold:
            discount = bonus.get("discount", 0)

    final_price = current_price * (1 - discount)
    return round(final_price, 2)


def get_available_weapon_suppliers(user_reputation_data):
    """Ottiene i fornitori armi disponibili per l'utente"""
    available = {}

    for supplier_id, supplier_config in WEAPON_SUPPLIERS_CONFIG.items():
        user_rep = user_reputation_data.get(supplier_id, 0)
        if user_rep >= supplier_config["min_reputation"]:
            available[supplier_id] = supplier_config

    return available


def get_max_order_value(supplier_id, user_reputation):
    """Calcola il valore massimo ordinabile da un fornitore armi"""
    supplier = WEAPON_SUPPLIERS_CONFIG[supplier_id]
    base_max = supplier["max_value_per_order"]

    # Bonus reputazione
    for rep_threshold, bonus in supplier["reputation_bonuses"].items():
        if user_reputation >= rep_threshold:
            base_max = bonus.get("max_value", base_max)

    return base_max


def get_supplier_weapons(supplier_id, user_reputation=0):
    """Ottiene le armi disponibili da un fornitore"""
    supplier = WEAPON_SUPPLIERS_CONFIG[supplier_id]
    specialties = supplier["specialties"]

    available_weapons = {}

    for weapon_id, weapon_data in WEAPONS_DATABASE.items():
        # Controlla se l'utente ha abbastanza reputazione per l'arma
        if user_reputation < weapon_data["min_reputation"]:
            continue

        # Controlla se l'arma è nella specialità del fornitore
        if "tutto" in specialties or weapon_data["category"] in specialties:
            available_weapons[weapon_id] = weapon_data

    return available_weapons


def check_weapon_supplier_role(user, guild):
    """Controlla se l'utente ha il ruolo richiesto per i fornitori armi"""
    if WEAPON_SUPPLIER_ROLE_ID is None:
        return True  # Nessun controllo ruolo se ID non impostato

    required_role = guild.get_role(WEAPON_SUPPLIER_ROLE_ID)
    if not required_role:
        return True  # Se il ruolo non esiste, permetti l'accesso

    return required_role in user.roles


# ========== VIEWS SISTEMA FORNITORI ARMI ==========

class WeaponSupplierMainView(discord.ui.View):
    def __init__(self, guild, user):
        super().__init__(timeout=300)
        self.guild = guild
        self.user = user

    @discord.ui.button(label='🔫 Lista Fornitori', style=discord.ButtonStyle.primary, emoji='🔫')
    async def list_weapon_suppliers(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        # Controlla ruolo
        if not check_weapon_supplier_role(interaction.user, self.guild):
            role = self.guild.get_role(WEAPON_SUPPLIER_ROLE_ID)
            role_name = role.name if role else f"ID {WEAPON_SUPPLIER_ROLE_ID}"
            await interaction.response.send_message(
                f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori di armi!", ephemeral=True)
            return

        reputation_data = get_weapon_supplier_reputation()
        user_rep_data = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {})
        available_suppliers = get_available_weapon_suppliers(user_rep_data)

        if not available_suppliers:
            embed = discord.Embed(
                title="❌ Nessun Fornitore Disponibile",
                description="Non hai abbastanza reputazione per accedere ai fornitori di armi. Costruisci la tua reputazione nel mondo criminale.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(
            title="🔫 Fornitori di Armi Disponibili",
            description="Seleziona un fornitore per vedere l'arsenale disponibile",
            color=discord.Color.dark_red()
        )

        for supplier_id, supplier_config in available_suppliers.items():
            user_rep = user_rep_data.get(supplier_id, 0)
            max_value = get_max_order_value(supplier_id, user_rep)
            location = WEAPON_LOCATIONS[supplier_config["location"]]

            specialties_text = ", ".join([WEAPON_CATEGORIES[spec]["name"] for spec in supplier_config["specialties"] if
                                          spec in WEAPON_CATEGORIES])
            if "tutto" in supplier_config["specialties"]:
                specialties_text = "Tutte le categorie"

            embed.add_field(
                name=f"{supplier_config['emoji']} {supplier_config['name']}",
                value=f"**Reputazione:** {user_rep}\n**Budget max:** €{max_value:,}\n**Specialità:** {specialties_text}\n**Location:** {location['emoji']} {location['name']}\n**Rischio:** {location['risk_level']}",
                inline=True
            )

        view = WeaponSupplierSelectionView(list(available_suppliers.keys()), self.guild, interaction.user)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='📊 Mia Reputazione', style=discord.ButtonStyle.secondary, emoji='📊')
    async def my_weapon_reputation(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        # Controlla ruolo
        if not check_weapon_supplier_role(interaction.user, self.guild):
            role = self.guild.get_role(WEAPON_SUPPLIER_ROLE_ID)
            role_name = role.name if role else f"ID {WEAPON_SUPPLIER_ROLE_ID}"
            await interaction.response.send_message(
                f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori di armi!", ephemeral=True)
            return

        reputation_data = get_weapon_supplier_reputation()
        user_rep_data = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {})

        embed = discord.Embed(
            title=f"📊 Reputazione Armi - {interaction.user.display_name}",
            color=discord.Color.orange()
        )

        if not user_rep_data:
            embed.description = "Non hai ancora reputazione con nessun fornitore di armi. Completa ordini per aumentare la tua reputazione!"
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        for supplier_id, reputation in user_rep_data.items():
            if supplier_id in WEAPON_SUPPLIERS_CONFIG:
                supplier = WEAPON_SUPPLIERS_CONFIG[supplier_id]

                # Trova il prossimo bonus
                next_bonus = None
                for threshold in sorted(supplier["reputation_bonuses"].keys()):
                    if reputation < threshold:
                        next_bonus = threshold
                        break

                bonus_text = ""
                if next_bonus:
                    needed = next_bonus - reputation
                    bonus_text = f"\n**Prossimo bonus:** {next_bonus} (-{needed} punti)"
                else:
                    bonus_text = "\n**Status:** 🌟 Massimo livello!"

                embed.add_field(
                    name=f"{supplier['emoji']} {supplier['name']}",
                    value=f"**Reputazione:** {reputation}{bonus_text}",
                    inline=True
                )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label='📦 Ordini Attivi', style=discord.ButtonStyle.gray, emoji='📦')
    async def active_weapon_orders(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        # Controlla ruolo
        if not check_weapon_supplier_role(interaction.user, self.guild):
            role = self.guild.get_role(WEAPON_SUPPLIER_ROLE_ID)
            role_name = role.name if role else f"ID {WEAPON_SUPPLIER_ROLE_ID}"
            await interaction.response.send_message(
                f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori di armi!", ephemeral=True)
            return

        orders_data = get_weapon_supplier_orders()
        user_orders = orders_data.get(str(self.guild.id), {}).get(str(interaction.user.id), [])

        if not user_orders:
            embed = discord.Embed(
                title="📭 Nessun Ordine Attivo",
                description="Non hai ordini di armi in corso con i fornitori.",
                color=discord.Color(0x808080)
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(
            title="📦 I Tuoi Ordini Armi Attivi",
            color=discord.Color.orange()
        )

        for i, order in enumerate(user_orders, 1):
            supplier = WEAPON_SUPPLIERS_CONFIG[order['supplier_id']]
            location = WEAPON_LOCATIONS[supplier['location']]
            weapon = WEAPONS_DATABASE[order['weapon_id']]

            delivery_time = datetime.fromtimestamp(order['delivery_time'])
            time_left = delivery_time - datetime.now()

            if time_left.total_seconds() > 0:
                status = f"⏰ Pronto <t:{int(order['delivery_time'])}:R>"
            else:
                status = "✅ **PRONTO PER IL RITIRO!**"

            embed.add_field(
                name=f"📦 Ordine #{i}",
                value=f"**Fornitore:** {supplier['emoji']} {supplier['name']}\n**Arma:** {weapon['name']}\n**Prezzo:** €{order['total_price']:,}\n**Location:** {location['emoji']} {location['name']}\n**Status:** {status}",
                inline=True
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label='📋 Catalogo Armi', style=discord.ButtonStyle.green, emoji='📋')
    async def weapon_catalog(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        view = WeaponCatalogView(self.guild, interaction.user)
        embed = discord.Embed(
            title="📋 Catalogo Armi Completo",
            description="Esplora tutte le categorie di armi disponibili",
            color=discord.Color.blue()
        )

        for category_id, category_data in WEAPON_CATEGORIES.items():
            weapons_in_category = [w for w in WEAPONS_DATABASE.values() if w["category"] == category_id]
            embed.add_field(
                name=f"{category_data['emoji']} {category_data['name']}",
                value=f"**{len(weapons_in_category)} armi disponibili**\n{category_data['description']}",
                inline=True
            )

        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


class WeaponCatalogView(discord.ui.View):
    def __init__(self, guild, user):
        super().__init__(timeout=300)
        self.guild = guild
        self.user = user

        # Crea bottoni per ogni categoria
        for category_id, category_data in WEAPON_CATEGORIES.items():
            button = discord.ui.Button(
                label=f"{category_data['emoji']} {category_data['name'][:12]}",
                style=discord.ButtonStyle.secondary,
                custom_id=f"cat_{category_id}"
            )
            button.callback = self.create_category_callback(category_id)
            self.add_item(button)

    def create_category_callback(self, category_id):
        async def category_callback(interaction):
            category = WEAPON_CATEGORIES[category_id]
            weapons_in_category = [(k, v) for k, v in WEAPONS_DATABASE.items() if v["category"] == category_id]

            embed = discord.Embed(
                title=f"{category['emoji']} {category['name']}",
                description=category['description'],
                color=discord.Color.dark_blue()
            )

            # Ordina per prezzo
            weapons_in_category.sort(key=lambda x: x[1]["base_price"])

            for weapon_id, weapon_data in weapons_in_category:
                embed.add_field(
                    name=f"🔫 {weapon_data['name']}",
                    value=f"**Prezzo base:** €{weapon_data['base_price']:,}\n**Calibro:** {weapon_data['caliber']}\n**Rep. min:** {weapon_data['min_reputation']}\n{weapon_data['description']}",
                    inline=True
                )

            await interaction.response.send_message(embed=embed, ephemeral=True)

        return category_callback


class WeaponSupplierSelectionView(discord.ui.View):
    def __init__(self, supplier_ids, guild, user):
        super().__init__(timeout=180)
        self.supplier_ids = supplier_ids
        self.guild = guild
        self.user = user

        # Crea bottoni per ogni fornitore (max 5)
        for i, supplier_id in enumerate(supplier_ids[:5]):
            supplier = WEAPON_SUPPLIERS_CONFIG[supplier_id]
            button = discord.ui.Button(
                label=f"{supplier['emoji']} {supplier['name'][:20]}...",
                style=discord.ButtonStyle.secondary,
                custom_id=f"wsupplier_{i}"
            )
            button.callback = self.create_supplier_callback(supplier_id)
            self.add_item(button)

    def create_supplier_callback(self, supplier_id):
        async def supplier_callback(interaction):
            supplier = WEAPON_SUPPLIERS_CONFIG[supplier_id]
            location = WEAPON_LOCATIONS[supplier['location']]

            reputation_data = get_weapon_supplier_reputation()
            user_rep = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {}).get(supplier_id, 0)
            max_value = get_max_order_value(supplier_id, user_rep)

            # Ottieni armi disponibili
            available_weapons = get_supplier_weapons(supplier_id, user_rep)

            embed = discord.Embed(
                title=f"{supplier['emoji']} {supplier['name']}",
                description=supplier['description'],
                color=discord.Color.dark_red()
            )

            embed.add_field(
                name="📍 Location di Ritiro",
                value=f"{location['emoji']} **{location['name']}**\n{location['description']}\n**Livello di Rischio:** {location['risk_level']}",
                inline=False
            )

            embed.add_field(
                name="📊 La Tua Situazione",
                value=f"**Reputazione:** {user_rep}\n**Budget max ordine:** €{max_value:,}",
                inline=True
            )

            # Mostra alcune armi esempio
            sample_weapons = list(available_weapons.items())[:3]
            if sample_weapons:
                weapons_text = ""
                for weapon_id, weapon_data in sample_weapons:
                    current_price = calculate_weapon_price(supplier_id, weapon_id, user_rep)
                    weapons_text += f"• **{weapon_data['name']}** - €{current_price:,}\n"

                if len(available_weapons) > 3:
                    weapons_text += f"... e altre {len(available_weapons) - 3} armi"

                embed.add_field(
                    name="🔫 Armi Disponibili (esempi)",
                    value=weapons_text,
                    inline=False
                )
            else:
                embed.add_field(
                    name="❌ Nessuna Arma Disponibile",
                    value="Aumenta la tua reputazione per sbloccare armi da questo fornitore.",
                    inline=False
                )

            # Prossimi bonus reputazione
            next_bonuses = []
            for threshold, bonus in supplier['reputation_bonuses'].items():
                if user_rep < threshold:
                    next_bonuses.append(
                        f"**{threshold}:** Budget €{bonus.get('max_value', 'N/A'):,}, -{bonus.get('discount', 0) * 100:.0f}% sconto")
                    if len(next_bonuses) >= 2:
                        break

            if next_bonuses:
                embed.add_field(
                    name="🎯 Prossimi Bonus",
                    value="\n".join(next_bonuses),
                    inline=False
                )

            view = WeaponSupplierDetailView(supplier_id, self.guild, interaction.user)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        return supplier_callback


class WeaponSupplierDetailView(discord.ui.View):
    def __init__(self, supplier_id, guild, user):
        super().__init__(timeout=300)
        self.supplier_id = supplier_id
        self.guild = guild
        self.user = user

    @discord.ui.button(label='🛒 Sfoglia Arsenale', style=discord.ButtonStyle.green, emoji='🛒')
    async def browse_arsenal(self, interaction: discord.Interaction, button: discord.ui.Button):
        reputation_data = get_weapon_supplier_reputation()
        user_rep = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {}).get(self.supplier_id,
                                                                                                     0)

        available_weapons = get_supplier_weapons(self.supplier_id, user_rep)

        if not available_weapons:
            await interaction.response.send_message(
                "❌ Nessuna arma disponibile da questo fornitore con la tua reputazione attuale!", ephemeral=True)
            return

        view = WeaponCategorySelectionView(self.supplier_id, available_weapons, self.guild, interaction.user)

        supplier = WEAPON_SUPPLIERS_CONFIG[self.supplier_id]
        embed = discord.Embed(
            title=f"🛒 Arsenale - {supplier['name']}",
            description="Seleziona una categoria di armi:",
            color=discord.Color.green()
        )

        # Raggruppa per categoria
        categories_count = {}
        for weapon_data in available_weapons.values():
            category = weapon_data["category"]
            categories_count[category] = categories_count.get(category, 0) + 1

        for category_id, count in categories_count.items():
            if category_id in WEAPON_CATEGORIES:
                category = WEAPON_CATEGORIES[category_id]
                embed.add_field(
                    name=f"{category['emoji']} {category['name']}",
                    value=f"**{count} armi disponibili**",
                    inline=True
                )

        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='📍 Info Location', style=discord.ButtonStyle.gray, emoji='📍')
    async def location_info(self, interaction: discord.Interaction, button: discord.ui.Button):
        supplier = WEAPON_SUPPLIERS_CONFIG[self.supplier_id]
        location = WEAPON_LOCATIONS[supplier['location']]

        embed = discord.Embed(
            title=f"📍 {location['name']}",
            description=location['description'],
            color=discord.Color.purple()
        )

        embed.add_field(
            name="⚠️ Livello di Rischio",
            value=location['risk_level'],
            inline=True
        )

        embed.add_field(
            name="🚗 Come Arrivarci",
            value="Raggiungi la location indicata. Le operazioni con armi richiedono massima discrezione!",
            inline=False
        )

        # Info aggiuntive basate sul rischio
        risk_info = {
            "Basso": "🟢 Area relativamente sicura",
            "Medio": "🟡 Presenza moderata delle forze dell'ordine",
            "Alto": "🟠 Area sorvegliata, rischio elevato",
            "Estremo": "🔴 Zona ad altissimo rischio, pianifica con cura"
        }

        embed.add_field(
            name="ℹ️ Informazioni Operative",
            value=risk_info.get(location['risk_level'], "Informazioni non disponibili"),
            inline=False
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)


class WeaponCategorySelectionView(discord.ui.View):
    def __init__(self, supplier_id, available_weapons, guild, user):
        super().__init__(timeout=180)
        self.supplier_id = supplier_id
        self.available_weapons = available_weapons
        self.guild = guild
        self.user = user

        # Raggruppa armi per categoria
        categories = {}
        for weapon_id, weapon_data in available_weapons.items():
            category = weapon_data["category"]
            if category not in categories:
                categories[category] = []
            categories[category].append((weapon_id, weapon_data))

        # Crea bottoni per ogni categoria
        for category_id, weapons in categories.items():
            if category_id in WEAPON_CATEGORIES:
                category_data = WEAPON_CATEGORIES[category_id]
                button = discord.ui.Button(
                    label=f"{category_data['emoji']} {category_data['name'][:15]}",
                    style=discord.ButtonStyle.secondary,
                    custom_id=f"wcat_{category_id}"
                )
                button.callback = self.create_category_callback(category_id, weapons)
                self.add_item(button)

    def create_category_callback(self, category_id, weapons):
        async def category_callback(interaction):
            category = WEAPON_CATEGORIES[category_id]
            supplier = WEAPON_SUPPLIERS_CONFIG[self.supplier_id]

            reputation_data = get_weapon_supplier_reputation()
            user_rep = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {}).get(
                self.supplier_id, 0)

            embed = discord.Embed(
                title=f"{category['emoji']} {category['name']} - {supplier['name']}",
                description=f"Scegli l'arma da ordinare:",
                color=discord.Color.blue()
            )

            # Ordina per prezzo
            weapons.sort(key=lambda x: x[1]["base_price"])

            view = WeaponSelectionView(self.supplier_id, [w[0] for w in weapons], self.guild, interaction.user)

            for weapon_id, weapon_data in weapons:
                current_price = calculate_weapon_price(self.supplier_id, weapon_id, user_rep)

                embed.add_field(
                    name=f"🔫 {weapon_data['name']}",
                    value=f"**Prezzo:** €{current_price:,}\n**Calibro:** {weapon_data['caliber']}\n{weapon_data['description'][:50]}...",
                    inline=True
                )

            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        return category_callback


class WeaponSelectionView(discord.ui.View):
    def __init__(self, supplier_id, weapon_ids, guild, user):
        super().__init__(timeout=180)
        self.supplier_id = supplier_id
        self.weapon_ids = weapon_ids
        self.guild = guild
        self.user = user

        # Crea bottoni per ogni arma (max 5 per view)
        for i, weapon_id in enumerate(weapon_ids[:5]):
            weapon = WEAPONS_DATABASE[weapon_id]
            button = discord.ui.Button(
                label=f"🔫 {weapon['name'][:20]}",
                style=discord.ButtonStyle.secondary,
                custom_id=f"weapon_{i}"
            )
            button.callback = self.create_weapon_callback(weapon_id)
            self.add_item(button)

    def create_weapon_callback(self, weapon_id):
        async def weapon_callback(interaction):
            weapon = WEAPONS_DATABASE[weapon_id]
            supplier = WEAPON_SUPPLIERS_CONFIG[self.supplier_id]

            reputation_data = get_weapon_supplier_reputation()
            user_rep = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {}).get(
                self.supplier_id, 0)

            current_price = calculate_weapon_price(self.supplier_id, weapon_id, user_rep)
            max_budget = get_max_order_value(self.supplier_id, user_rep)

            if current_price > max_budget:
                await interaction.response.send_message(
                    f"❌ Il prezzo di quest'arma (€{current_price:,}) supera il tuo budget massimo (€{max_budget:,})! Aumenta la tua reputazione.",
                    ephemeral=True)
                return

            # Tempo di consegna: 45-120 minuti per armi
            delivery_minutes = random.randint(45, 120)
            delivery_time = time.time() + (delivery_minutes * 60)

            embed = discord.Embed(
                title="🛒 Conferma Ordine Arma",
                description=f"Confermi l'acquisto da **{supplier['name']}**?",
                color=discord.Color.orange()
            )

            embed.add_field(name="🔫 Arma", value=f"{weapon['name']}\n{weapon['description']}", inline=False)
            embed.add_field(name="💰 Prezzo", value=f"€{current_price:,}", inline=True)
            embed.add_field(name="🔧 Calibro", value=weapon['caliber'], inline=True)
            embed.add_field(name="📍 Ritiro",
                            value=f"{WEAPON_LOCATIONS[supplier['location']]['emoji']} {WEAPON_LOCATIONS[supplier['location']]['name']}",
                            inline=True)
            embed.add_field(name="⏰ Tempo Consegna", value=f"~{delivery_minutes} minuti", inline=True)
            embed.add_field(name="📊 Reputazione Guadagnata", value=f"+{int(current_price / 10000)} punti", inline=True)
            embed.add_field(name="⚠️ Rischio", value=WEAPON_LOCATIONS[supplier['location']]['risk_level'], inline=True)

            view = WeaponOrderConfirmView(self.supplier_id, weapon_id, current_price, delivery_time, self.guild)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        return weapon_callback


class WeaponOrderConfirmView(discord.ui.View):
    def __init__(self, supplier_id, weapon_id, total_price, delivery_time, guild):
        super().__init__(timeout=60)
        self.supplier_id = supplier_id
        self.weapon_id = weapon_id
        self.total_price = total_price
        self.delivery_time = delivery_time
        self.guild = guild

    @discord.ui.button(label='✅ Conferma Acquisto', style=discord.ButtonStyle.green, emoji='✅')
    async def confirm_weapon_order(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Simula successo ordine (92% di successo per armi)
        success = random.randint(1, 100) <= 92

        if success:
            # Salva l'ordine
            orders_data = get_weapon_supplier_orders()
            guild_orders = orders_data.get(str(self.guild.id), {})
            user_orders = guild_orders.get(str(interaction.user.id), [])

            new_order = {
                'supplier_id': self.supplier_id,
                'weapon_id': self.weapon_id,
                'total_price': self.total_price,
                'delivery_time': self.delivery_time,
                'order_time': time.time(),
                'status': 'in_transit'
            }

            user_orders.append(new_order)
            guild_orders[str(interaction.user.id)] = user_orders
            orders_data[str(self.guild.id)] = guild_orders
            save_weapon_supplier_orders(orders_data)

            # Aumenta reputazione (1 punto ogni €10k spesi)
            reputation_data = get_weapon_supplier_reputation()
            guild_rep = reputation_data.get(str(self.guild.id), {})
            user_rep = guild_rep.get(str(interaction.user.id), {})

            rep_gain = int(self.total_price / 10000)  # 1 punto per €10k
            user_rep[self.supplier_id] = user_rep.get(self.supplier_id, 0) + rep_gain

            guild_rep[str(interaction.user.id)] = user_rep
            reputation_data[str(self.guild.id)] = guild_rep
            save_weapon_supplier_reputation(reputation_data)

            supplier = WEAPON_SUPPLIERS_CONFIG[self.supplier_id]
            weapon = WEAPONS_DATABASE[self.weapon_id]
            location = WEAPON_LOCATIONS[supplier['location']]

            embed = discord.Embed(
                title="✅ Ordine Arma Confermato!",
                description=f"Il tuo ordine da **{supplier['name']}** è stato piazzato con successo!",
                color=discord.Color.green()
            )

            embed.add_field(name="🔫 Arma", value=weapon['name'], inline=True)
            embed.add_field(name="📍 Ritiro", value=f"{location['emoji']} {location['name']}", inline=True)
            embed.add_field(name="⏰ Pronto", value=f"<t:{int(self.delivery_time)}:R>", inline=True)
            embed.add_field(name="🎯 Reputazione", value=f"+{rep_gain} punti con {supplier['name']}", inline=False)
            embed.add_field(name="💡 Prossimo Passo",
                            value="Recati alla location quando l'ordine sarà pronto per il ritiro!", inline=False)
            embed.add_field(name="⚠️ Attenzione",
                            value=f"Livello di rischio: **{location['risk_level']}** - Usa massima cautela!",
                            inline=False)

        else:
            # Ordine fallito
            reasons = [
                "Il fornitore ha avuto problemi con le autorità federali",
                "La spedizione è stata intercettata dall'ATF",
                "Problemi logistici con il trasporto dell'armamento",
                "Il fornitore è sotto sorveglianza",
                "Interferenze nelle comunicazioni sicure"
            ]
            reason = random.choice(reasons)

            embed = discord.Embed(
                title="❌ Ordine Fallito!",
                description=f"Il tuo ordine da **{WEAPON_SUPPLIERS_CONFIG[self.supplier_id]['name']}** è fallito!",
                color=discord.Color.red()
            )
            embed.add_field(name="🚫 Motivo", value=reason, inline=False)
            embed.add_field(name="💡 Suggerimento", value="Riprova più tardi o contatta un altro fornitore",
                            inline=False)

        # Disabilita bottoni
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label='❌ Annulla', style=discord.ButtonStyle.red, emoji='❌')
    async def cancel_weapon_order(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="❌ Ordine Annullato",
            description="Hai annullato l'ordine dell'arma.",
            color=discord.Color(0x808080)
        )

        # Disabilita bottoni
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)


# ========== COMANDI FORNITORI ARMI ==========

@bot.command(name='armi')
async def weapons_menu(ctx):
    """Menu principale fornitori armi"""

    # Controlla ruolo se configurato
    if not check_weapon_supplier_role(ctx.author, ctx.guild):
        role = ctx.guild.get_role(WEAPON_SUPPLIER_ROLE_ID)
        role_name = role.name if role else f"ID {WEAPON_SUPPLIER_ROLE_ID}"

        embed = discord.Embed(
            title="❌ Accesso Negato",
            description=f"Hai bisogno del ruolo **{role_name}** per accedere al sistema fornitori di armi!",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title="🔫 Sistema Fornitori Armi",
        description="Accesso al mercato nero delle armi da fuoco",
        color=discord.Color.dark_red()
    )

    embed.add_field(
        name="📋 Come Funziona",
        value="1️⃣ Costruisci reputazione nel mondo criminale\n2️⃣ Sblocca fornitori e armi più potenti\n3️⃣ Ritira gli ordini in location segrete\n4️⃣ Ottieni sconti con alta reputazione",
        inline=False
    )

    embed.add_field(
        name="🎯 Sistema Reputazione",
        value="• Guadagni **1 punto** ogni €10k spesi\n• La reputazione sblocca arsenali migliori\n• Ogni fornitore ha la sua reputazione separata",
        inline=False
    )

    embed.add_field(
        name="📍 Location Segrete",
        value="Gli ordini vanno ritirati in location militari e depositi clandestini. Alcune sono estremamente pericolose!",
        inline=False
    )

    embed.add_field(
        name="⚠️ Livelli di Rischio",
        value="🟢 **Basso** - Sicuro\n🟡 **Medio** - Attenzione\n🟠 **Alto** - Pericoloso\n🔴 **Estremo** - Mortale",
        inline=False
    )

    view = WeaponSupplierMainView(ctx.guild, ctx.author)
    await ctx.send(embed=embed, view=view)


@bot.command(name='ritira_arma')
async def pickup_weapon_order(ctx, order_number: int = None):
    """Ritira un ordine di armi completato"""

    # Controlla ruolo se configurato
    if not check_weapon_supplier_role(ctx.author, ctx.guild):
        role = ctx.guild.get_role(WEAPON_SUPPLIER_ROLE_ID)
        role_name = role.name if role else f"ID {WEAPON_SUPPLIER_ROLE_ID}"
        await ctx.send(f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori di armi!")
        return

    orders_data = get_weapon_supplier_orders()
    user_orders = orders_data.get(str(ctx.guild.id), {}).get(str(ctx.author.id), [])

    if not user_orders:
        await ctx.send("❌ Non hai ordini di armi da ritirare!")
        return

    if order_number is None:
        # Mostra lista ordini pronti
        ready_orders = []
        for i, order in enumerate(user_orders, 1):
            if order['delivery_time'] <= time.time():
                ready_orders.append((i, order))

        if not ready_orders:
            embed = discord.Embed(
                title="⏰ Nessun Ordine Pronto",
                description="Tutti i tuoi ordini di armi sono ancora in transito.",
                color=discord.Color.orange()
            )

            for i, order in enumerate(user_orders, 1):
                supplier = WEAPON_SUPPLIERS_CONFIG[order['supplier_id']]
                weapon = WEAPONS_DATABASE[order['weapon_id']]
                time_left = order['delivery_time'] - time.time()
                if time_left > 0:
                    embed.add_field(
                        name=f"📦 Ordine #{i}",
                        value=f"**Fornitore:** {supplier['emoji']} {supplier['name']}\n**Arma:** {weapon['name']}\n**Pronto:** <t:{int(order['delivery_time'])}:R>",
                        inline=True
                    )

            await ctx.send(embed=embed)
            return

        embed = discord.Embed(
            title="📦 Ordini Armi Pronti",
            description="Usa `!ritira_arma <numero>` per ritirare un ordine specifico",
            color=discord.Color.green()
        )

        for order_num, order in ready_orders:
            supplier = WEAPON_SUPPLIERS_CONFIG[order['supplier_id']]
            weapon = WEAPONS_DATABASE[order['weapon_id']]
            location = WEAPON_LOCATIONS[supplier['location']]

            embed.add_field(
                name=f"📦 Ordine #{order_num} - PRONTO!",
                value=f"**Fornitore:** {supplier['emoji']} {supplier['name']}\n**Arma:** {weapon['name']}\n**Location:** {location['emoji']} {location['name']}\n**Valore:** €{order['total_price']:,}\n**Rischio:** {location['risk_level']}",
                inline=True
            )

        await ctx.send(embed=embed)
        return

    # Ritira ordine specifico
    if order_number < 1 or order_number > len(user_orders):
        await ctx.send(f"❌ Ordine #{order_number} non trovato! Hai {len(user_orders)} ordini totali.")
        return

    order = user_orders[order_number - 1]

    if order['delivery_time'] > time.time():
        time_left = order['delivery_time'] - time.time()
        minutes_left = int(time_left / 60)
        await ctx.send(f"❌ L'ordine #{order_number} non è ancora pronto! Tempo rimanente: {minutes_left} minuti.")
        return

    # Simula ritiro (88% successo per armi - più rischioso)
    success = random.randint(1, 100) <= 88

    supplier = WEAPON_SUPPLIERS_CONFIG[order['supplier_id']]
    weapon = WEAPONS_DATABASE[order['weapon_id']]
    location = WEAPON_LOCATIONS[supplier['location']]

    if success:
        # Ritiro riuscito
        embed = discord.Embed(
            title="✅ Ritiro Arma Completato!",
            description=f"Hai ritirato con successo la tua arma da **{supplier['name']}**!",
            color=discord.Color.green()
        )

        embed.add_field(name="🔫 Arma Ritirata", value=f"{weapon['name']}\n{weapon['description']}", inline=False)
        embed.add_field(name="📍 Location", value=f"{location['emoji']} {location['name']}", inline=True)
        embed.add_field(name="💰 Valore", value=f"€{order['total_price']:,}", inline=True)
        embed.add_field(name="🔧 Calibro", value=weapon['caliber'], inline=True)
        embed.add_field(name="🎯 Status", value="✅ Arma aggiunta al tuo arsenale", inline=False)
        embed.add_field(name="⚠️ Ricorda", value="Usa l'arma responsabilmente e mantieni il massimo riserbo.",
                        inline=False)

        # Rimuovi ordine dalla lista
        user_orders.pop(order_number - 1)

    else:
        # Ritiro fallito
        risks = [
            "Raid dell'ATF nella zona",
            "Il fornitore è stato arrestato",
            "Area sotto sorveglianza FBI",
            "Controlli militari imprevisti",
            "Operazione antidroga in corso",
            "Il deposito è stato compromesso"
        ]
        risk = random.choice(risks)

        embed = discord.Embed(
            title="❌ Ritiro Fallito!",
            description=f"Non sei riuscito a ritirare l'arma da **{supplier['name']}**!",
            color=discord.Color.red()
        )

        embed.add_field(name="🚫 Motivo", value=risk, inline=False)
        embed.add_field(name="📍 Location", value=f"{location['emoji']} {location['name']}", inline=True)
        embed.add_field(name="⚠️ Conseguenze",
                        value="L'ordine è stato perso e il fornitore potrebbe essere compromesso!", inline=False)
        embed.add_field(name="💡 Suggerimento", value="Aspetta prima di ricontattare questo fornitore.", inline=False)

        # Rimuovi ordine anche se fallito
        user_orders.pop(order_number - 1)

    # Salva modifiche
    orders_data[str(ctx.guild.id)][str(ctx.author.id)] = user_orders
    save_weapon_supplier_orders(orders_data)

    await ctx.send(embed=embed)


@bot.command(name='reputazione_armi', aliases=['rep_armi'])
async def weapon_reputation_command(ctx, member: discord.Member = None):
    """Mostra la reputazione con i fornitori di armi"""

    # Controlla ruolo se configurato
    if not check_weapon_supplier_role(ctx.author, ctx.guild):
        role = ctx.guild.get_role(WEAPON_SUPPLIER_ROLE_ID)
        role_name = role.name if role else f"ID {WEAPON_SUPPLIER_ROLE_ID}"
        await ctx.send(f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori di armi!")
        return

    target_user = member or ctx.author

    # Solo admin possono vedere reputazione altrui
    if member and not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Solo gli amministratori possono vedere la reputazione di altri utenti!")
        return

    reputation_data = get_weapon_supplier_reputation()
    user_rep_data = reputation_data.get(str(ctx.guild.id), {}).get(str(target_user.id), {})

    embed = discord.Embed(
        title=f"📊 Reputazione Armi - {target_user.display_name}",
        color=discord.Color.dark_red()
    )

    if not user_rep_data:
        embed.description = "Nessuna reputazione con i fornitori di armi ancora stabilita."
        await ctx.send(embed=embed)
        return

    total_reputation = sum(user_rep_data.values())
    embed.description = f"**Reputazione Totale:** {total_reputation} punti"

    for supplier_id, reputation in user_rep_data.items():
        if supplier_id in WEAPON_SUPPLIERS_CONFIG:
            supplier = WEAPON_SUPPLIERS_CONFIG[supplier_id]

            # Trova livello attuale
            current_level = 0
            next_bonus = None
            current_bonus = None

            for threshold in sorted(supplier["reputation_bonuses"].keys()):
                if reputation >= threshold:
                    current_level = threshold
                    current_bonus = supplier["reputation_bonuses"][threshold]
                else:
                    next_bonus = threshold
                    break

            level_text = f"**Punti:** {reputation}"
            if current_bonus:
                level_text += f"\n**Livello:** {current_level}"
                level_text += f"\n**Budget max:** €{current_bonus.get('max_value', 'N/A'):,}"
                level_text += f"\n**Sconto:** {current_bonus.get('discount', 0) * 100:.0f}%"

            if next_bonus:
                needed = next_bonus - reputation
                level_text += f"\n**Prossimo:** {next_bonus} (-{needed})"
            else:
                level_text += f"\n🌟 **Livello Massimo!**"

            embed.add_field(
                name=f"{supplier['emoji']} {supplier['name']}",
                value=level_text,
                inline=True
            )

    await ctx.send(embed=embed)


@bot.command(name='location_armi')
async def weapon_locations(ctx):
    """Mostra tutte le location dei fornitori di armi"""

    # Controlla ruolo se configurato
    if not check_weapon_supplier_role(ctx.author, ctx.guild):
        role = ctx.guild.get_role(WEAPON_SUPPLIER_ROLE_ID)
        role_name = role.name if role else f"ID {WEAPON_SUPPLIER_ROLE_ID}"
        await ctx.send(f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori di armi!")
        return

    embed = discord.Embed(
        title="📍 Location Fornitori Armi",
        description="Depositi segreti e basi militari per ritiro armamenti",
        color=discord.Color.dark_purple()
    )

    # Raggruppa fornitori per location
    location_suppliers = {}
    for supplier_id, supplier_config in WEAPON_SUPPLIERS_CONFIG.items():
        location_key = supplier_config['location']
        if location_key not in location_suppliers:
            location_suppliers[location_key] = []
        location_suppliers[location_key].append(supplier_config)

    for location_key, suppliers in location_suppliers.items():
        location = WEAPON_LOCATIONS[location_key]

        suppliers_text = ""
        for supplier in suppliers:
            suppliers_text += f"• {supplier['emoji']} {supplier['name']}\n"

        # Emoji per livello di rischio
        risk_emoji = {
            "Basso": "🟢",
            "Medio": "🟡",
            "Alto": "🟠",
            "Estremo": "🔴"
        }

        embed.add_field(
            name=f"{location['emoji']} {location['name']}",
            value=f"**Descrizione:** {location['description']}\n**Rischio:** {risk_emoji.get(location['risk_level'], '⚪')} {location['risk_level']}\n\n**Fornitori:**\n{suppliers_text}",
            inline=True
        )

    embed.set_footer(text="⚠️ Le location ad alto rischio richiedono pianificazione accurata!")
    await ctx.send(embed=embed)


@bot.command(name='catalogo_armi')
async def weapon_catalog_command(ctx, categoria: str = None):
    """Mostra il catalogo completo delle armi disponibili"""

    if categoria:
        # Mostra categoria specifica
        category_id = None
        for cat_id, cat_data in WEAPON_CATEGORIES.items():
            if categoria.lower() in cat_data['name'].lower() or categoria.lower() == cat_id:
                category_id = cat_id
                break

        if not category_id:
            available_cats = [f"`{cat_data['name']}`" for cat_data in WEAPON_CATEGORIES.values()]
            await ctx.send(
                f"❌ Categoria '{categoria}' non trovata!\n**Categorie disponibili:** {', '.join(available_cats)}")
            return

        category = WEAPON_CATEGORIES[category_id]
        weapons_in_category = [(k, v) for k, v in WEAPONS_DATABASE.items() if v["category"] == category_id]

        embed = discord.Embed(
            title=f"{category['emoji']} {category['name']}",
            description=category['description'],
            color=discord.Color.blue()
        )

        # Ordina per prezzo
        weapons_in_category.sort(key=lambda x: x[1]["base_price"])

        for weapon_id, weapon_data in weapons_in_category:
            embed.add_field(
                name=f"🔫 {weapon_data['name']}",
                value=f"**Prezzo base:** €{weapon_data['base_price']:,}\n**Calibro:** {weapon_data['caliber']}\n**Rep. min:** {weapon_data['min_reputation']}\n{weapon_data['description'][:100]}...",
                inline=True
            )

        await ctx.send(embed=embed)
    else:
        # Mostra panoramica categorie
        embed = discord.Embed(
            title="📋 Catalogo Armi Completo",
            description="Tutte le categorie di armi disponibili nel mercato nero",
            color=discord.Color.blue()
        )

        total_weapons = len(WEAPONS_DATABASE)
        embed.add_field(
            name="📊 Statistiche Generali",
            value=f"**Armi totali:** {total_weapons}\n**Categorie:** {len(WEAPON_CATEGORIES)}\n**Range prezzi:** €{min(w['base_price'] for w in WEAPONS_DATABASE.values()):,} - €{max(w['base_price'] for w in WEAPONS_DATABASE.values()):,}",
            inline=False
        )

        for category_id, category_data in WEAPON_CATEGORIES.items():
            weapons_in_category = [w for w in WEAPONS_DATABASE.values() if w["category"] == category_id]
            min_price = min(w['base_price'] for w in weapons_in_category)
            max_price = max(w['base_price'] for w in weapons_in_category)

            embed.add_field(
                name=f"{category_data['emoji']} {category_data['name']}",
                value=f"**{len(weapons_in_category)} armi**\n{category_data['description']}\n€{min_price:,} - €{max_price:,}",
                inline=True
            )

        embed.add_field(
            name="💡 Come Usare",
            value="Usa `!catalogo_armi <categoria>` per vedere i dettagli di una categoria specifica",
            inline=False
        )

        await ctx.send(embed=embed)


# ========== COMANDI ADMIN FORNITORI ARMI ==========

@bot.command(name='set_weapon_role')
@commands.has_permissions(administrator=True)
async def set_weapon_supplier_role(ctx, role: discord.Role = None):
    """Imposta il ruolo richiesto per accedere ai fornitori di armi (admin)"""
    global WEAPON_SUPPLIER_ROLE_ID

    if role is None:
        WEAPON_SUPPLIER_ROLE_ID = None
        embed = discord.Embed(
            title="✅ Ruolo Fornitori Armi Rimosso",
            description="Il controllo del ruolo per i fornitori di armi è stato disabilitato. Tutti possono accedere.",
            color=discord.Color.green()
        )
    else:
        WEAPON_SUPPLIER_ROLE_ID = role.id
        embed = discord.Embed(
            title="✅ Ruolo Fornitori Armi Impostato",
            description=f"Solo gli utenti con il ruolo {role.mention} possono accedere ai fornitori di armi.",
            color=discord.Color.green()
        )
        embed.add_field(name="🆔 ID Ruolo", value=f"`{role.id}`", inline=False)

    await ctx.send(embed=embed)


@bot.command(name='add_weapon_reputation')
@commands.has_permissions(administrator=True)
async def add_weapon_reputation(ctx, member: discord.Member, supplier_name: str, amount: int):
    """Aggiungi reputazione armi manualmente (admin)"""

    # Trova fornitore
    supplier_id = None
    for sid, config in WEAPON_SUPPLIERS_CONFIG.items():
        if supplier_name.lower() in config['name'].lower():
            supplier_id = sid
            break

    if not supplier_id:
        available_suppliers = [config['name'] for config in WEAPON_SUPPLIERS_CONFIG.values()]
        await ctx.send(
            f"❌ Fornitore '{supplier_name}' non trovato!\n**Fornitori disponibili:** {', '.join(available_suppliers)}")
        return

    reputation_data = get_weapon_supplier_reputation()
    guild_rep = reputation_data.get(str(ctx.guild.id), {})
    user_rep = guild_rep.get(str(member.id), {})

    old_rep = user_rep.get(supplier_id, 0)
    new_rep = max(0, old_rep + amount)
    user_rep[supplier_id] = new_rep

    guild_rep[str(member.id)] = user_rep
    reputation_data[str(ctx.guild.id)] = guild_rep
    save_weapon_supplier_reputation(reputation_data)

    supplier = WEAPON_SUPPLIERS_CONFIG[supplier_id]

    embed = discord.Embed(
        title="✅ Reputazione Armi Modificata",
        description=f"Reputazione di {member.mention} con **{supplier['name']}** modificata!",
        color=discord.Color.green()
    )

    embed.add_field(name="👤 Utente", value=member.display_name, inline=True)
    embed.add_field(name="🔫 Fornitore", value=f"{supplier['emoji']} {supplier['name']}", inline=True)
    embed.add_field(name="📊 Cambiamento", value=f"{old_rep} → {new_rep} ({amount:+})", inline=True)

    await ctx.send(embed=embed)


@bot.command(name='clear_weapon_orders')
@commands.has_permissions(administrator=True)
async def clear_weapon_orders(ctx, member: discord.Member = None):
    """Cancella tutti gli ordini di armi di un utente (admin)"""

    orders_data = get_weapon_supplier_orders()
    guild_orders = orders_data.get(str(ctx.guild.id), {})

    if member:
        # Cancella ordini di un utente specifico
        if str(member.id) in guild_orders:
            del guild_orders[str(member.id)]
            orders_data[str(ctx.guild.id)] = guild_orders
            save_weapon_supplier_orders(orders_data)

            await ctx.send(f"✅ Tutti gli ordini di armi di {member.mention} sono stati cancellati!")
        else:
            await ctx.send(f"❌ {member.mention} non ha ordini di armi attivi!")
    else:
        # Cancella tutti gli ordini del server
        orders_data[str(ctx.guild.id)] = {}
        save_weapon_supplier_orders(orders_data)

        await ctx.send("✅ Tutti gli ordini di armi del server sono stati cancellati!")


@bot.command(name='weapon_stats')
@commands.has_permissions(administrator=True)
async def weapon_supplier_stats(ctx):
    """Statistiche complete del sistema fornitori armi (admin)"""

    reputation_data = get_weapon_supplier_reputation()
    orders_data = get_weapon_supplier_orders()

    guild_rep = reputation_data.get(str(ctx.guild.id), {})
    guild_orders = orders_data.get(str(ctx.guild.id), {})

    embed = discord.Embed(
        title="📊 Statistiche Sistema Fornitori Armi",
        description="Panoramica completa dell'attività del mercato nero",
        color=discord.Color.dark_red()
    )

    # Statistiche generali
    total_users = len(guild_rep)
    total_orders = sum(len(orders) for orders in guild_orders.values())
    total_weapons = len(WEAPONS_DATABASE)

    embed.add_field(name="👥 Utenti Attivi", value=total_users, inline=True)
    embed.add_field(name="📦 Ordini Totali", value=total_orders, inline=True)
    embed.add_field(name="🔫 Armi Catalogate", value=total_weapons, inline=True)

    # Top utenti per reputazione
    top_users = []
    for user_id, user_rep in guild_rep.items():
        total_rep = sum(user_rep.values())
        member = ctx.guild.get_member(int(user_id))
        if member and total_rep > 0:
            top_users.append((member.display_name, total_rep))

    top_users.sort(key=lambda x: x[1], reverse=True)

    if top_users:
        top_text = ""
        for i, (name, rep) in enumerate(top_users[:5], 1):
            top_text += f"{i}. **{name}** - {rep} punti\n"

        embed.add_field(name="🏆 Top Reputazione", value=top_text, inline=False)

    # Statistiche per fornitore
    supplier_stats = {}
    for user_rep in guild_rep.values():
        for supplier_id, rep in user_rep.items():
            if supplier_id not in supplier_stats:
                supplier_stats[supplier_id] = {'total_rep': 0, 'users': 0}
            supplier_stats[supplier_id]['total_rep'] += rep
            supplier_stats[supplier_id]['users'] += 1

    if supplier_stats:
        stats_text = ""
        for supplier_id, stats in supplier_stats.items():
            if supplier_id in WEAPON_SUPPLIERS_CONFIG:
                supplier = WEAPON_SUPPLIERS_CONFIG[supplier_id]
                avg_rep = stats['total_rep'] / stats['users']
                stats_text += f"{supplier['emoji']} **{supplier['name']}**\n"
                stats_text += f"  Utenti: {stats['users']} | Media rep: {avg_rep:.1f}\n\n"

        embed.add_field(name="📈 Statistiche Fornitori", value=stats_text, inline=False)

    # Statistiche armi per categoria
    category_stats = {}
    for weapon_data in WEAPONS_DATABASE.values():
        category = weapon_data['category']
        if category not in category_stats:
            category_stats[category] = 0
        category_stats[category] += 1

    cat_text = ""
    for category_id, count in category_stats.items():
        if category_id in WEAPON_CATEGORIES:
            category = WEAPON_CATEGORIES[category_id]
            cat_text += f"{category['emoji']} {category['name']}: {count}\n"

    embed.add_field(name="🔫 Armi per Categoria", value=cat_text, inline=False)

    await ctx.send(embed=embed)


# ========== HELP FORNITORI ARMI ==========

@bot.command(name='help_armi')
async def help_weapon_suppliers(ctx):
    """Guida completa al sistema fornitori armi"""
    embed = discord.Embed(
        title="🔫 Guida Sistema Fornitori Armi",
        description="Guida completa al mercato nero delle armi da fuoco",
        color=discord.Color.dark_red()
    )

    embed.add_field(
        name="👤 Comandi Utente",
        value="• `!armi` - Menu principale\n• `!ritira_arma [numero]` - Ritira ordini\n• `!reputazione_armi` - La tua reputazione\n• `!location_armi` - Location segrete\n• `!catalogo_armi [categoria]` - Catalogo completo",
        inline=False
    )

    embed.add_field(
        name="👑 Comandi Admin",
        value="• `!set_weapon_role @ruolo` - Imposta ruolo richiesto\n• `!add_weapon_reputation @user fornitore punti` - Modifica reputazione\n• `!clear_weapon_orders [@user]` - Cancella ordini\n• `!weapon_stats` - Statistiche complete",
        inline=False
    )

    embed.add_field(
        name="🎯 Sistema Reputazione",
        value="• **1 punto** ogni €10k spesi\n• Sblocca arsenali militari\n• Sconti fino al 28%\n• Budget fino a €25M (max livello)\n• Accesso a location segrete",
        inline=False
    )

    embed.add_field(
        name="📍 Location & Rischi",
        value="• **🟢 Basso:** Sicure per principianti\n• **🟡 Medio:** Attenzione moderata\n• **🟠 Alto:** Operazioni pericolose\n• **🔴 Estremo:** Solo per professionisti",
        inline=False
    )

    embed.add_field(
        name="🔫 Categorie Armi",
        value="• **Corpo a Corpo** - €5k-65k\n• **Pistole** - €85k-450k\n• **SMG/Mitra** - €285k-520k\n• **Shotgun** - €180k-780k\n• **Fucili d'Assalto** - €580k-1.15M\n• **Cecchini** - €980k-2.45M\n• **Mitragliatrici** - €850k-2.18M",
        inline=False
    )

    embed.add_field(
        name="💡 Consigli Strategici",
        value="• Inizia con **Contatti di Strada** (rep 0)\n• Costruisci reputazione gradualmente\n• Ordini costosi = più reputazione\n• Location pericolose = fornitori migliori\n• Pianifica i ritiri con cura",
        inline=False
    )

    embed.add_field(
        name="🏢 Progressione Fornitori",
        value="• **🏠 Contatti di Strada** (0 rep) - Armi base\n• **🎖️ Veterani di Guerra** (50 rep) - Militari standard\n• **🌍 Mercenari Internazionali** (100 rep) - Arsenale diversificato\n• **🇲🇽 Cartello Messicano** (150 rep) - Armi pesanti\n• **💼 Broker Elite** (200 rep) - Tecnologia avanzata\n• **🔒 Insider Militare** (300 rep) - Armi classificate\n• **🕳️ Network Underground** (400 rep) - Prototipi sperimentali",
        inline=False
    )

    embed.add_field(
        name="⚠️ Sicurezza Operativa",
        value="• Usa sempre massima discrezione\n• Evita pattern prevedibili\n• Location ad alto rischio = maggiori ricompense\n• Fallimenti possono compromettere fornitori\n• La reputazione è tutto nel mercato nero",
        inline=False
    )

    await ctx.send(embed=embed)


# ========== TASK AUTOMATICI FORNITORI ARMI ==========

@tasks.loop(minutes=30)
async def check_weapon_supplier_orders():
    """Controlla ordini armi completati dai fornitori"""
    try:
        orders_data = get_weapon_supplier_orders()
        current_time = time.time()

        for guild_id, guild_orders in orders_data.items():
            guild = bot.get_guild(int(guild_id))
            if not guild:
                continue

            for user_id, user_orders in guild_orders.items():
                user = guild.get_member(int(user_id))
                if not user:
                    continue

                for order in user_orders:
                    # Controlla se l'ordine è appena diventato pronto
                    if (order.get('status') == 'in_transit' and
                            order['delivery_time'] <= current_time):

                        # Marca come pronto
                        order['status'] = 'ready'

                        # Invia notifica all'utente
                        try:
                            supplier = WEAPON_SUPPLIERS_CONFIG[order['supplier_id']]
                            weapon = WEAPONS_DATABASE[order['weapon_id']]
                            location = WEAPON_LOCATIONS[supplier['location']]

                            embed = discord.Embed(
                                title="🔫 Ordine Arma Pronto!",
                                description=f"{user.mention}, la tua arma da **{supplier['name']}** è pronta per il ritiro!",
                                color=discord.Color.green()
                            )

                            embed.add_field(
                                name="📍 Location di Ritiro",
                                value=f"{location['emoji']} **{location['name']}**\n{location['description']}",
                                inline=False
                            )

                            embed.add_field(
                                name="🔫 Dettagli Ordine",
                                value=f"**Arma:** {weapon['name']}\n**Calibro:** {weapon['caliber']}\n**Valore:** €{order['total_price']:,}",
                                inline=True
                            )

                            embed.add_field(
                                name="⚠️ Livello di Rischio",
                                value=f"**{location['risk_level']}**\nPianifica il ritiro con massima cautela!",
                                inline=True
                            )

                            embed.add_field(
                                name="💡 Come Ritirare",
                                value="Usa `!ritira_arma` per vedere tutti gli ordini pronti o `!ritira_arma <numero>` per questo specifico ordine.",
                                inline=False
                            )

                            embed.add_field(
                                name="🚨 Sicurezza",
                                value="Mantieni il massimo riserbo e fai attenzione a non essere seguito!",
                                inline=False
                            )

                            # Prova a inviare in DM, se fallisce prova in un canale generale
                            try:
                                await user.send(embed=embed)
                            except:
                                # Se DM fallisce, prova a trovare un canale generale
                                general_channel = discord.utils.get(guild.text_channels, name='generale') or \
                                                  discord.utils.get(guild.text_channels, name='general') or \
                                                  discord.utils.get(guild.text_channels, name='chat') or \
                                                  guild.text_channels[0] if guild.text_channels else None

                                if general_channel:
                                    await general_channel.send(embed=embed)

                        except Exception as e:
                            print(f"Errore nell'invio notifica ordine arma: {e}")

        # Salva modifiche
        save_weapon_supplier_orders(orders_data)

    except Exception as e:
        print(f"Errore nel controllo ordini fornitori armi: {e}")


# ========== GESTIONE ERRORI FORNITORI ARMI ==========

@set_weapon_supplier_role.error
@add_weapon_reputation.error
@clear_weapon_orders.error
@weapon_supplier_stats.error
async def weapon_supplier_admin_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Permessi Insufficienti",
            description="Solo gli amministratori possono usare questo comando!",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)


# ========== INIZIALIZZAZIONE SISTEMA FORNITORI ARMI ==========

def initialize_weapon_supplier_system():
    """Inizializza il sistema fornitori armi"""
    # Crea file base se non esistono
    if not os.path.exists(WEAPON_SUPPLIERS_FILE):
        save_distribution_data(WEAPON_SUPPLIERS_FILE, {})

    if not os.path.exists(WEAPON_REPUTATION_FILE):
        save_distribution_data(WEAPON_REPUTATION_FILE, {})

    if not os.path.exists(WEAPON_ORDERS_FILE):
        save_distribution_data(WEAPON_ORDERS_FILE, {})

    print("✅ Sistema fornitori armi inizializzato!")
    print(f"🔐 Controllo ruolo armi: {'Attivo' if WEAPON_SUPPLIER_ROLE_ID else 'Disattivato'}")
    if WEAPON_SUPPLIER_ROLE_ID:
        print(f"   ID Ruolo richiesto: {WEAPON_SUPPLIER_ROLE_ID}")
    print(f"🔫 Armi catalogate: {len(WEAPONS_DATABASE)}")
    print(f"🏢 Fornitori configurati: {len(WEAPON_SUPPLIERS_CONFIG)}")
    print(f"📍 Location operative: {len(WEAPON_LOCATIONS)}")


# ========== COMANDI DI TESTING ARMI ==========

@bot.command(name='test_armi')
@commands.has_permissions(administrator=True)
async def test_weapon_suppliers(ctx):
    """Testa il funzionamento del sistema fornitori armi (admin)"""

    embed = discord.Embed(
        title="🧪 Test Sistema Fornitori Armi",
        description="Verifica dello stato del sistema",
        color=discord.Color.dark_blue()
    )

    # Test file
    files_status = []
    test_files = [WEAPON_SUPPLIERS_FILE, WEAPON_REPUTATION_FILE, WEAPON_ORDERS_FILE]
    file_names = ["Dati Fornitori", "Reputazione", "Ordini"]

    for i, file_path in enumerate(test_files):
        status = "✅" if os.path.exists(file_path) else "❌"
        files_status.append(f"{status} {file_names[i]}")

    embed.add_field(
        name="📁 File Sistema",
        value="\n".join(files_status),
        inline=True
    )

    # Test configurazione
    config_status = []
    config_status.append(f"✅ Fornitori configurati: {len(WEAPON_SUPPLIERS_CONFIG)}")
    config_status.append(f"✅ Armi catalogate: {len(WEAPONS_DATABASE)}")
    config_status.append(f"✅ Location operative: {len(WEAPON_LOCATIONS)}")
    config_status.append(f"✅ Categorie armi: {len(WEAPON_CATEGORIES)}")
    config_status.append(
        f"{'✅' if WEAPON_SUPPLIER_ROLE_ID else '⚠️'} Controllo ruolo: {'Attivo' if WEAPON_SUPPLIER_ROLE_ID else 'Disattivato'}")

    embed.add_field(
        name="⚙️ Configurazione",
        value="\n".join(config_status),
        inline=True
    )

    # Test comandi
    weapon_commands = ['armi', 'ritira_arma', 'reputazione_armi', 'location_armi', 'catalogo_armi']
    loaded_commands = [cmd.name for cmd in bot.commands]

    commands_status = []
    for cmd in weapon_commands:
        status = "✅" if cmd in loaded_commands else "❌"
        commands_status.append(f"{status} !{cmd}")

    embed.add_field(
        name="🎮 Comandi",
        value="\n".join(commands_status),
        inline=True
    )

    # Test task
    task_status = "✅ Attivo" if check_weapon_supplier_orders.is_running() else "❌ Non attivo"

    embed.add_field(
        name="⏰ Task Automatici",
        value=f"🔫 Controllo ordini armi: {task_status}",
        inline=False
    )

    # Statistiche rapide
    reputation_data = get_weapon_supplier_reputation()
    orders_data = get_weapon_supplier_orders()

    guild_rep = reputation_data.get(str(ctx.guild.id), {})
    guild_orders = orders_data.get(str(ctx.guild.id), {})

    total_users = len(guild_rep)
    total_orders = sum(len(orders) for orders in guild_orders.values())

    embed.add_field(
        name="📊 Statistiche Rapide",
        value=f"👥 Utenti con reputazione: {total_users}\n📦 Ordini armi attivi: {total_orders}",
        inline=False
    )

    # Range prezzi
    min_price = min(w['base_price'] for w in WEAPONS_DATABASE.values())
    max_price = max(w['base_price'] for w in WEAPONS_DATABASE.values())

    embed.add_field(
        name="💰 Range Prezzi",
        value=f"**Minimo:** €{min_price:,}\n**Massimo:** €{max_price:,}",
        inline=False
    )

    await ctx.send(embed=embed)


# ========== AGGIORNAMENTO HELP COMPLETO ==========

@bot.command(name='help_armi_integrazione')
async def help_weapon_integration(ctx):
    """Informazioni sull'integrazione del sistema fornitori armi"""
    embed = discord.Embed(
        title="🔗 Integrazione Sistema Fornitori Armi",
        description="Come il sistema armi si integra con i sistemi esistenti",
        color=discord.Color.dark_purple()
    )

    embed.add_field(
        name="🏪 Integrazione Distribuzione Droga",
        value="• Sistema di reputazione separato ma complementare\n• Location diverse per evitare conflitti\n• Meccaniche simili per facilità d'uso\n• Rischi e ricompense bilanciate",
        inline=False
    )

    embed.add_field(
        name="🌍 Integrazione Fornitori Droga",
        value="• Sistema parallelo con stessa struttura\n• File di dati separati\n• Task automatici indipendenti\n• Controlli di ruolo separati",
        inline=False
    )

    embed.add_field(
        name="🎯 Controllo Accessi",
        value="• Sistema di ruoli indipendente\n• Reputazione specifica per armi\n• Progressione graduale del contenuto\n• Accesso limitabile per categoria",
        inline=False
    )

    embed.add_field(
        name="📊 Economia Bilanciata",
        value="• Prezzi molto alti per realismo\n• Sistema di reputazione che premia fedeltà\n• Sconti significativi ad alti livelli\n• Budget crescenti con esperienza",
        inline=False
    )

    embed.add_field(
        name="🚀 Installazione",
        value="Per installare il sistema fornitori armi:\n1️⃣ Aggiungi il codice al file main.py\n2️⃣ Imposta WEAPON_SUPPLIER_ROLE_ID se necessario\n3️⃣ Riavvia il bot\n4️⃣ Usa `!armi` per testare",
        inline=False
    )

    await ctx.send(embed=embed)


# rapine
# ========== SISTEMA RAPINE ==========

import asyncio
from datetime import datetime, timedelta

# File per i dati delle rapine
ROBBERIES_FILE = 'robberies.json'

# ID del ruolo polizia da taggare (modifica qui il tuo ID)
POLICE_ROLE_ID = 1250240452985356288

# Configurazione rapine
ROBBERY_TYPES = {
    "minimarket": {
        "name": "Minimarket",
        "emoji": "🏪",
        "description": "Rapina a un piccolo negozio di quartiere",
        "max_robbers": 2,
        "max_police": 2,
        "weapons_allowed": ["pistole"],
        "hostages_allowed": 0,
        "armor_allowed": False,
        "helmets_allowed": False,
        "external_members": False,
        "time_minutes": 5,
        "required_item": "grimaldello",
        "base_reward": 100000,
        "reward_variation": 0.2,  # ±20%
        "action_text": "scassinare la cassaforte"
    },
    "suburban": {
        "name": "Suburban",
        "emoji": "🏬",
        "description": "Rapina al negozio di abbigliamento",
        "max_robbers": 3,
        "max_police": 4,
        "weapons_allowed": ["pistole", "mitra"],
        "hostages_allowed": 1,
        "armor_allowed": True,
        "helmets_allowed": False,
        "external_members": False,
        "time_minutes": 10,
        "required_item": "piede di porco",
        "base_reward": 300000,
        "reward_variation": 0.15,
        "action_text": "aprire la cassaforte"
    },
    "gioielleria": {
        "name": "Gioielleria",
        "emoji": "💎",
        "description": "Rapina alla gioielleria di lusso",
        "max_robbers": 5,
        "max_police": 5,
        "weapons_allowed": ["tutte tranne cecchino ed esplosivi"],
        "hostages_allowed": 2,
        "armor_allowed": True,
        "helmets_allowed": False,
        "external_members": False,
        "time_minutes": 15,
        "required_item": "sega elettrica",
        "base_reward": 800000,
        "reward_variation": 0.25,
        "action_text": "spaccare le vetrine",
        "special_reward": "200 Gioielli convertibili al Mercato Nero"
    },
    "armeria": {
        "name": "Armeria",
        "emoji": "🔫",
        "description": "Rapina all'armeria cittadina",
        "max_robbers": 4,
        "max_police": 5,
        "weapons_allowed": ["pistole"],
        "hostages_allowed": 1,
        "armor_allowed": True,
        "helmets_allowed": False,
        "external_members": False,
        "time_minutes": 10,  # Tempo variabile nel codice
        "required_item": "sega elettrica",
        "base_reward": 100000,  # Cassaforte + armi
        "reward_variation": 0.3,
        "action_text": "aprire le vetrate",
        "special_reward": "Armi varie + Cassaforte €100k"
    },
    "banca": {
        "name": "Banca Centrale",
        "emoji": "🏦",
        "description": "Rapina alla banca principale della città",
        "max_robbers": 8,  # 7 + 1 esterno
        "max_police": 8,  # 7 + 1 pilota
        "weapons_allowed": ["tutte le armi"],
        "hostages_allowed": 5,
        "armor_allowed": True,
        "helmets_allowed": True,
        "external_members": True,
        "time_minutes": 15,
        "required_item": "trapano",
        "base_reward": 2500000,
        "reward_variation": 0.1,
        "action_text": "scassinare il caveau",
        "special_reward": "Cassette di sicurezza: +€300k max"
    },
    "vanilla": {
        "name": "Vanilla Unicorn",
        "emoji": "💃",
        "description": "Rapina al club notturno",
        "max_robbers": 4,  # 3 + 1 esterno
        "max_police": 4,
        "weapons_allowed": ["pistole", "mitra"],
        "hostages_allowed": 0,
        "armor_allowed": True,
        "helmets_allowed": False,
        "external_members": True,
        "time_minutes": 10,
        "required_item": "codice a barre",
        "base_reward": 500000,
        "reward_variation": 0.2,
        "action_text": "aprire la cassa nell'ufficio"
    },
    "casino": {
        "name": "Diamond Casino",
        "emoji": "🎰",
        "description": "Rapina al casinò più prestigioso",
        "max_robbers": 8,  # 7 + 1 esterno
        "max_police": 8,  # 7 + 1 cecchino
        "weapons_allowed": ["qualsiasi arma", "C4", "fumogeni"],
        "hostages_allowed": 4,
        "armor_allowed": True,
        "helmets_allowed": True,
        "external_members": True,
        "time_minutes": 20,
        "required_item": "dispositivo hacking o tesserino Gruppe Sechs",
        "base_reward": 5000000,
        "reward_variation": 0.15,
        "action_text": "aprire il caveau con turbina laser",
        "special_reward": "2500 Diamanti Grezzi = €5M puliti"
    },
    "metro": {
        "name": "Stazione Metro",
        "emoji": "🚇",
        "description": "Rapina multipla ai passeggeri della metro",
        "max_robbers": 6,  # 5 + 1 esterno
        "max_police": 6,
        "weapons_allowed": ["pistole", "fumogeni"],
        "hostages_allowed": 2,  # civili nella metro
        "armor_allowed": True,
        "helmets_allowed": False,
        "external_members": True,
        "time_minutes": 0,  # Tempo variabile
        "required_item": "borsone",
        "base_reward": 10000,  # Per persona
        "reward_variation": 0.5,
        "action_text": "rapinare i passeggeri",
        "special_reward": "€10k per persona rapinata (3 min ciascuna)"
    }
}

# Variabili globali rapine
active_robberies = {}
last_robbery_time = {}


# ========== FUNZIONI RAPINE ==========

def get_robberies_data():
    """Ottiene i dati delle rapine"""
    return load_data(ROBBERIES_FILE)


def save_robberies_data(data):
    """Salva i dati delle rapine"""
    save_data(ROBBERIES_FILE, data)


def can_start_robbery(guild_id):
    """Controlla se è possibile iniziare una rapina (15 minuti di cooldown)"""
    last_time = last_robbery_time.get(guild_id, 0)
    current_time = time.time()
    return (current_time - last_time) >= 900  # 15 minuti = 900 secondi


def calculate_robbery_reward(robbery_type, hostages=0):
    """Calcola il bottino della rapina"""
    config = ROBBERY_TYPES[robbery_type]
    base = config["base_reward"]
    variation = config["reward_variation"]

    # Variazione casuale del bottino
    multiplier = random.uniform(1 - variation, 1 + variation)
    total_reward = base * multiplier

    # Aggiungi soldi ostaggi (€50k per ostaggio)
    hostage_money = hostages * 50000

    return int(total_reward), hostage_money


def get_police_role(guild):
    """Ottiene il ruolo polizia"""
    if POLICE_ROLE_ID:
        return guild.get_role(POLICE_ROLE_ID)

    # Cerca ruoli comuni della polizia
    police_names = ["polizia", "police", "FDO", "fdo", "Polizia", "Police", "POLIZIA", "POLICE"]
    for name in police_names:
        role = discord.utils.get(guild.roles, name=name)
        if role:
            return role
    return None


# ========== VIEWS SISTEMA RAPINE ==========

class RobberyMainView(discord.ui.View):
    def __init__(self, guild, user):
        super().__init__(timeout=300)
        self.guild = guild
        self.user = user

    @discord.ui.button(label='🏪 Rapine Piccole', style=discord.ButtonStyle.green, emoji='🏪')
    async def small_robberies(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        small_robberies = ["minimarket", "suburban", "armeria", "vanilla"]
        view = RobberySelectionView(small_robberies, self.guild, interaction.user)

        embed = discord.Embed(
            title="🏪 Rapine di Piccola Scala",
            description="Rapine più semplici con rischi e ricompense moderate",
            color=discord.Color.green()
        )

        for robbery_id in small_robberies:
            config = ROBBERY_TYPES[robbery_id]
            embed.add_field(
                name=f"{config['emoji']} {config['name']}",
                value=f"**Rapinatori:** {config['max_robbers']}\n**Tempo:** {config['time_minutes']} min\n**Bottino:** €{config['base_reward']:,}",
                inline=True
            )

        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='💎 Rapine Grandi', style=discord.ButtonStyle.red, emoji='💎')
    async def big_robberies(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        big_robberies = ["gioielleria", "banca", "casino", "metro"]
        view = RobberySelectionView(big_robberies, self.guild, interaction.user)

        embed = discord.Embed(
            title="💎 Rapine di Grande Scala",
            description="Rapine complesse con alti rischi e grandi ricompense",
            color=discord.Color.red()
        )

        for robbery_id in big_robberies:
            config = ROBBERY_TYPES[robbery_id]
            reward_text = f"€{config['base_reward']:,}"
            if config.get('special_reward'):
                reward_text += f" + {config['special_reward']}"

            embed.add_field(
                name=f"{config['emoji']} {config['name']}",
                value=f"**Rapinatori:** {config['max_robbers']}\n**Tempo:** {config['time_minutes']} min\n**Bottino:** {reward_text}",
                inline=True
            )

        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='📋 Regolamento', style=discord.ButtonStyle.gray, emoji='📋')
    async def robbery_rules(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        embed = discord.Embed(
            title="📋 Regolamento Rapine",
            description="Regole generali per tutte le rapine",
            color=discord.Color.blue()
        )

        embed.add_field(
            name="⏰ Limite Tempo",
            value="15 minuti di attesa tra una rapina e l'altra per fazione",
            inline=False
        )

        embed.add_field(
            name="👥 Ostaggi",
            value="• 5 minuti di contrattazione per ogni ostaggio\n• Massimo €50.000 per ostaggio\n• Ostaggi falsi = WARN\n• Obbligatorio chiamare la polizia",
            inline=False
        )

        embed.add_field(
            name="🚔 Rinforzi Polizia",
            value="Solo durante inseguimento (1 pattuglia = +2 agenti)",
            inline=False
        )

        embed.add_field(
            name="🔧 Item Richiesti",
            value="Ogni rapina richiede item specifici nell'inventario",
            inline=False
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label='📊 Rapine Attive', style=discord.ButtonStyle.gray, emoji='📊')
    async def active_robberies_status(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        guild_robberies = active_robberies.get(str(self.guild.id), {})

        if not guild_robberies:
            embed = discord.Embed(
                title="📭 Nessuna Rapina Attiva",
                description="Non ci sono rapine in corso al momento.",
                color=discord.Color(0x808080)
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(
            title="📊 Rapine Attive",
            description=f"Rapine in corso: {len(guild_robberies)}",
            color=discord.Color.orange()
        )

        for robbery_id, robbery_data in guild_robberies.items():
            config = ROBBERY_TYPES[robbery_data['type']]
            time_left = robbery_data['end_time'] - time.time()

            if time_left > 0:
                minutes = int(time_left // 60)
                seconds = int(time_left % 60)
                status = f"⏰ {minutes}m {seconds}s rimanenti"
            else:
                status = "✅ Completata"

            embed.add_field(
                name=f"{config['emoji']} {config['name']}",
                value=f"**Leader:** <@{robbery_data['leader_id']}>\n**Status:** {status}\n**Canale:** <#{robbery_data['channel_id']}>",
                inline=True
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)


class RobberySelectionView(discord.ui.View):
    def __init__(self, robbery_types, guild, user):
        super().__init__(timeout=180)
        self.robbery_types = robbery_types
        self.guild = guild
        self.user = user

        # Crea bottoni per ogni tipo di rapina
        for robbery_id in robbery_types:
            config = ROBBERY_TYPES[robbery_id]
            button = discord.ui.Button(
                label=f"{config['emoji']} {config['name']}",
                style=discord.ButtonStyle.secondary,
                custom_id=f"robbery_{robbery_id}"
            )
            button.callback = self.create_robbery_callback(robbery_id)
            self.add_item(button)

    def create_robbery_callback(self, robbery_id):
        async def robbery_callback(interaction):
            config = ROBBERY_TYPES[robbery_id]

            # Controlla cooldown
            if not can_start_robbery(self.guild.id):
                last_time = last_robbery_time.get(self.guild.id, 0)
                next_allowed = last_time + 900
                cooldown_left = next_allowed - time.time()
                minutes_left = int(cooldown_left // 60)

                embed = discord.Embed(
                    title="⏰ Cooldown Attivo",
                    description=f"Devi aspettare ancora {minutes_left} minuti prima di iniziare una nuova rapina!",
                    color=discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            # Mostra dettagli rapina
            embed = discord.Embed(
                title=f"{config['emoji']} {config['name']}",
                description=config['description'],
                color=discord.Color.blue()
            )

            embed.add_field(
                name="👥 Partecipanti",
                value=f"**Max Rapinatori:** {config['max_robbers']}\n**Max Poliziotti:** {config['max_police']}",
                inline=True
            )

            embed.add_field(
                name="🔫 Armi Consentite",
                value=", ".join(config['weapons_allowed']).title(),
                inline=True
            )

            embed.add_field(
                name="👤 Ostaggi",
                value=f"Max {config['hostages_allowed']}" if config['hostages_allowed'] > 0 else "Non consentiti",
                inline=True
            )

            embed.add_field(
                name="🛡️ Equipaggiamento",
                value=f"**Giubbotti:** {'✅' if config['armor_allowed'] else '❌'}\n**Caschi:** {'✅' if config['helmets_allowed'] else '❌'}",
                inline=True
            )

            embed.add_field(
                name="⏰ Tempo",
                value=f"{config['time_minutes']} minuti" if config['time_minutes'] > 0 else "Variabile",
                inline=True
            )

            embed.add_field(
                name="🔧 Item Richiesto",
                value=config['required_item'].title(),
                inline=True
            )

            # Calcola bottino
            base_reward, _ = calculate_robbery_reward(robbery_id)
            reward_text = f"€{base_reward:,}"
            if config.get('special_reward'):
                reward_text += f"\n{config['special_reward']}"

            embed.add_field(
                name="💰 Bottino Stimato",
                value=reward_text,
                inline=False
            )

            view = RobberyConfirmView(robbery_id, self.guild, interaction.user)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        return robbery_callback


class RobberyConfirmView(discord.ui.View):
    def __init__(self, robbery_type, guild, user):
        super().__init__(timeout=60)
        self.robbery_type = robbery_type
        self.guild = guild
        self.user = user

    @discord.ui.button(label='🚨 INIZIA RAPINA', style=discord.ButtonStyle.danger, emoji='🚨')
    async def start_robbery(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = ROBBERY_TYPES[self.robbery_type]

        # Controlla se c'è già una rapina attiva di questo tipo
        guild_robberies = active_robberies.get(str(self.guild.id), {})
        if any(r['type'] == self.robbery_type for r in guild_robberies.values()):
            await interaction.response.send_message(f"❌ C'è già una rapina al {config['name']} in corso!",
                                                    ephemeral=True)
            return

        # Avvia la rapina
        await self.initiate_robbery(interaction)

    async def initiate_robbery(self, interaction):
        config = ROBBERY_TYPES[self.robbery_type]

        # Registra la rapina
        robbery_id = f"{self.robbery_type}_{int(time.time())}"
        end_time = time.time() + (config['time_minutes'] * 60) if config['time_minutes'] > 0 else 0

        robbery_data = {
            'id': robbery_id,
            'type': self.robbery_type,
            'leader_id': interaction.user.id,
            'leader_name': interaction.user.display_name,
            'channel_id': interaction.channel_id,
            'start_time': time.time(),
            'end_time': end_time,
            'status': 'in_progress'
        }

        # Salva nei dati attivi
        if str(self.guild.id) not in active_robberies:
            active_robberies[str(self.guild.id)] = {}
        active_robberies[str(self.guild.id)][robbery_id] = robbery_data

        # Aggiorna ultimo tempo rapina
        last_robbery_time[self.guild.id] = time.time()

        # Calcola bottino
        base_reward, hostage_money = calculate_robbery_reward(self.robbery_type)

        # ALLERTA POLIZIA
        police_role = get_police_role(self.guild)
        police_mention = police_role.mention if police_role else "@Polizia"

        alert_embed = discord.Embed(
            title="🚨 ALLERTA RAPINA IN CORSO! 🚨",
            description=f"**RAPINA AL {config['name'].upper()}**",
            color=discord.Color.red(),
            timestamp=datetime.utcnow()
        )

        alert_embed.add_field(name="📍 Obiettivo", value=f"{config['emoji']} {config['name']}", inline=True)
        alert_embed.add_field(name="👤 Leader", value=interaction.user.mention, inline=True)
        alert_embed.add_field(name="📅 Canale", value=f"<#{interaction.channel_id}>", inline=True)

        alert_embed.add_field(name="👥 Max Agenti", value=f"{config['max_police']} poliziotti", inline=True)
        alert_embed.add_field(name="🔫 Armi Nemiche", value=", ".join(config['weapons_allowed']).title(), inline=True)
        alert_embed.add_field(name="👤 Ostaggi Possibili", value=f"Max {config['hostages_allowed']}" if config[
                                                                                                           'hostages_allowed'] > 0 else "Nessuno",
                              inline=True)

        if config['time_minutes'] > 0:
            alert_embed.add_field(name="⏰ Tempo Stimato", value=f"{config['time_minutes']} minuti", inline=True)
            alert_embed.add_field(name="🏁 Fine Stimata", value=f"<t:{int(end_time)}:R>", inline=True)
        else:
            alert_embed.add_field(name="⏰ Tempo", value="Indeterminato", inline=True)

        alert_embed.add_field(name="🚨 ATTENZIONE", value="**Risposta immediata richiesta!**", inline=False)

        alert_embed.set_footer(text="Sistema Automatico di Allerta Rapine")

        # Invia allerta pubblica
        alert_msg = await interaction.channel.send(f"{police_mention} 🚨 **RAPINA IN CORSO!** 🚨", embed=alert_embed)

        # MESSAGGIO PER I RAPINATORI
        robber_embed = discord.Embed(
            title=f"🏴‍☠️ RAPINA INIZIATA: {config['name'].upper()}",
            description=f"**{interaction.user.display_name}** ha iniziato la rapina!",
            color=discord.Color.dark_red()
        )

        robber_embed.add_field(name="🎯 Obiettivo", value=config['description'], inline=False)
        robber_embed.add_field(name="⏰ Tempo Disponibile", value=f"{config['time_minutes']} minuti" if config[
                                                                                                           'time_minutes'] > 0 else "Tempo variabile",
                               inline=True)
        robber_embed.add_field(name="🔧 Azione Richiesta", value=f"Devi {config['action_text']}", inline=True)
        robber_embed.add_field(name="🛠️ Item Necessario", value=config['required_item'].title(), inline=True)

        robber_embed.add_field(name="💰 Bottino Stimato", value=f"€{base_reward:,}", inline=True)
        if config['hostages_allowed'] > 0:
            robber_embed.add_field(name="👤 Bonus Ostaggi",
                                   value=f"€50.000 per ostaggio (max {config['hostages_allowed']})", inline=True)

        if config.get('special_reward'):
            robber_embed.add_field(name="🎁 Bottino Speciale", value=config['special_reward'], inline=False)

        robber_embed.add_field(name="📋 Regole Importanti",
                               value="• Chiamare la polizia e avere risposta\n• Restare vicino all'obiettivo durante l'azione\n• Usare /me per le azioni RP\n• Rispettare i limiti di equipaggiamento",
                               inline=False)

        if config['time_minutes'] > 0:
            robber_embed.add_field(name="⏰ Timer", value=f"La rapina terminerà <t:{int(end_time)}:R>", inline=False)

        robber_embed.set_footer(text=f"Rapina ID: {robbery_id}")

        view = RobberyProgressView(robbery_id, self.guild, self.robbery_type)

        # Disabilita bottoni della conferma
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=robber_embed, view=view)

        # Avvia timer se necessario
        if config['time_minutes'] > 0:
            await self.start_robbery_timer(robbery_id, config['time_minutes'], interaction.channel)

    async def start_robbery_timer(self, robbery_id, total_minutes, channel):
        """Avvia il timer della rapina"""
        total_seconds = total_minutes * 60

        # Notifiche ai milestone (75%, 50%, 25%, 10%)
        notifications = [
            (int(total_seconds * 0.25), "75% completato"),
            (int(total_seconds * 0.50), "50% completato"),
            (int(total_seconds * 0.75), "25% rimanente"),
            (int(total_seconds * 0.90), "10% rimanente - AFFRETTATEVI!")
        ]

        start_time = time.time()

        for delay, message in notifications:
            await asyncio.sleep(delay)

            # Controlla se la rapina è ancora attiva
            guild_robberies = active_robberies.get(str(channel.guild.id), {})
            if robbery_id not in guild_robberies:
                break

            embed = discord.Embed(
                title="⏰ Aggiornamento Rapina",
                description=message,
                color=discord.Color.orange()
            )

            try:
                await channel.send(embed=embed)
            except:
                pass

        # Timer finale
        await asyncio.sleep(total_seconds - sum(delay for delay, _ in notifications))

        # Controlla se è ancora attiva
        guild_robberies = active_robberies.get(str(channel.guild.id), {})
        if robbery_id in guild_robberies:
            await self.complete_robbery(robbery_id, channel)

    async def complete_robbery(self, robbery_id, channel):
        """Completa automaticamente la rapina"""
        guild_robberies = active_robberies.get(str(channel.guild.id), {})
        if robbery_id not in guild_robberies:
            return

        robbery_data = guild_robberies[robbery_id]
        config = ROBBERY_TYPES[robbery_data['type']]

        # Rimuovi dalla lista attive
        del guild_robberies[robbery_id]

        # Calcola bottino finale
        base_reward, _ = calculate_robbery_reward(robbery_data['type'])

        embed = discord.Embed(
            title="⏰ TEMPO SCADUTO!",
            description=f"La rapina al {config['name']} è terminata automaticamente.",
            color=discord.Color.red()
        )

        embed.add_field(name="🏁 Risultato",
                        value="La rapina può essere considerata completata se le azioni RP sono state eseguite correttamente.",
                        inline=False)
        embed.add_field(name="💰 Bottino Teorico", value=f"€{base_reward:,}", inline=True)
        embed.add_field(name="📋 Nota", value="Il bottino effettivo dipende dal roleplay svolto.", inline=True)

        try:
            await channel.send(embed=embed)
        except:
            pass

    @discord.ui.button(label='❌ Annulla', style=discord.ButtonStyle.gray, emoji='❌')
    async def cancel_robbery(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="❌ Rapina Annullata",
            description="Hai annullato l'avvio della rapina.",
            color=discord.Color(0x808080)
        )

        # Disabilita bottoni
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)


class RobberyProgressView(discord.ui.View):
    def __init__(self, robbery_id, guild, robbery_type):
        super().__init__(timeout=None)  # Nessun timeout per rapine attive
        self.robbery_id = robbery_id
        self.guild = guild
        self.robbery_type = robbery_type

    @discord.ui.button(label='✅ Completa Rapina', style=discord.ButtonStyle.success, emoji='✅')
    async def complete_robbery_manual(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild_robberies = active_robberies.get(str(self.guild.id), {})

        if self.robbery_id not in guild_robberies:
            await interaction.response.send_message("❌ Questa rapina non è più attiva!", ephemeral=True)
            return

        robbery_data = guild_robberies[self.robbery_id]

        # Solo il leader può completare
        if interaction.user.id != robbery_data['leader_id']:
            await interaction.response.send_message("❌ Solo il leader della rapina può completarla!", ephemeral=True)
            return

        config = ROBBERY_TYPES[self.robbery_type]

        # Simula successo (90% base)
        success_rate = 90
        success = random.randint(1, 100) <= success_rate

        if success:
            # Rapina riuscita
            base_reward, hostage_money = calculate_robbery_reward(self.robbery_type)

            embed = discord.Embed(
                title="✅ RAPINA COMPLETATA CON SUCCESSO!",
                description=f"La rapina al {config['name']} è stata portata a termine!",
                color=discord.Color.green()
            )

            embed.add_field(name="🎯 Obiettivo", value=f"{config['emoji']} {config['name']}", inline=True)
            embed.add_field(name="👤 Leader", value=f"<@{robbery_data['leader_id']}>", inline=True)
            embed.add_field(name="⏰ Durata", value=f"{int((time.time() - robbery_data['start_time']) / 60)} minuti",
                            inline=True)

            embed.add_field(name="💰 Bottino Totale", value=f"€{base_reward:,}", inline=True)

            if config.get('special_reward'):
                embed.add_field(name="🎁 Bottino Speciale", value=config['special_reward'], inline=True)

            embed.add_field(name="🏆 Status", value="**SUCCESSO COMPLETO**", inline=True)

            # Informazioni aggiuntive per tipo specifico
            if self.robbery_type == "armeria":
                embed.add_field(name="🔫 Armi Ottenute",
                                value="• 2 Berette (5 min)\n• 2 Micro Uzi (10 min)\n• Cassaforte: €100.000",
                                inline=False)
            elif self.robbery_type == "casino":
                embed.add_field(name="💎 Conversione",
                                value="2500 Diamanti Grezzi → €5.000.000 (tramite contatto estero)", inline=False)
            elif self.robbery_type == "metro":
                people_robbed = random.randint(3, 8)
                metro_earnings = people_robbed * 10000
                embed.set_field_at(3, name="💰 Bottino Totale", value=f"€{metro_earnings:,}")
                embed.add_field(name="👥 Persone Rapinate", value=f"{people_robbed} passeggeri", inline=False)

        else:
            # Rapina fallita
            failure_reasons = [
                "La polizia è arrivata troppo in fretta",
                "L'allarme è scattato prima del previsto",
                "Un testimone ha chiamato i rinforzi",
                "Problemi tecnici con l'equipaggiamento",
                "Resistenza inaspettata del personale",
                "Intervento di sicurezza privata"
            ]
            reason = random.choice(failure_reasons)

            embed = discord.Embed(
                title="❌ RAPINA FALLITA!",
                description=f"La rapina al {config['name']} è fallita!",
                color=discord.Color.red()
            )

            embed.add_field(name="🚫 Motivo del Fallimento", value=reason, inline=False)
            embed.add_field(name="⚠️ Conseguenze",
                            value="• Possibile ricerca da parte della polizia\n• Aumento dell'allerta nella zona\n• Equipaggiamento potenzialmente perso",
                            inline=False)

        # Rimuovi rapina dalle attive
        del guild_robberies[self.robbery_id]

        # Disabilita bottoni
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label='📊 Info Rapina', style=discord.ButtonStyle.gray, emoji='📊')
    async def robbery_info(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild_robberies = active_robberies.get(str(self.guild.id), {})

        if self.robbery_id not in guild_robberies:
            await interaction.response.send_message("❌ Questa rapina non è più attiva!", ephemeral=True)
            return

        robbery_data = guild_robberies[self.robbery_id]
        config = ROBBERY_TYPES[self.robbery_type]

        embed = discord.Embed(
            title=f"📊 Info Rapina: {config['name']}",
            color=discord.Color.blue()
        )

        # Tempo trascorso
        elapsed_time = time.time() - robbery_data['start_time']
        elapsed_minutes = int(elapsed_time // 60)
        elapsed_seconds = int(elapsed_time % 60)

        embed.add_field(name="⏰ Tempo Trascorso", value=f"{elapsed_minutes}m {elapsed_seconds}s", inline=True)

        # Tempo rimanente
        if robbery_data['end_time'] > 0:
            time_left = max(0, robbery_data['end_time'] - time.time())
            minutes_left = int(time_left // 60)
            seconds_left = int(time_left % 60)
            embed.add_field(name="⏱️ Tempo Rimanente", value=f"{minutes_left}m {seconds_left}s", inline=True)
        else:
            embed.add_field(name="⏱️ Tempo", value="Indeterminato", inline=True)

        embed.add_field(name="👤 Leader", value=f"<@{robbery_data['leader_id']}>", inline=True)
        embed.add_field(name="🔧 Azione Richiesta", value=config['action_text'].title(), inline=True)
        embed.add_field(name="🛠️ Item Necessario", value=config['required_item'].title(), inline=True)
        embed.add_field(name="📋 Status", value="🔄 **IN CORSO**", inline=True)

        # Bottino stimato
        base_reward, _ = calculate_robbery_reward(self.robbery_type)
        embed.add_field(name="💰 Bottino Stimato", value=f"€{base_reward:,}", inline=False)

        if config.get('special_reward'):
            embed.add_field(name="🎁 Bottino Speciale", value=config['special_reward'], inline=False)

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label='🚨 Annulla Rapina', style=discord.ButtonStyle.danger, emoji='🚨')
    async def cancel_active_robbery(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild_robberies = active_robberies.get(str(self.guild.id), {})

        if self.robbery_id not in guild_robberies:
            await interaction.response.send_message("❌ Questa rapina non è più attiva!", ephemeral=True)
            return

        robbery_data = guild_robberies[self.robbery_id]

        # Solo il leader o admin possono annullare
        if (interaction.user.id != robbery_data['leader_id'] and
                not interaction.user.guild_permissions.administrator):
            await interaction.response.send_message("❌ Solo il leader della rapina o un amministratore può annullarla!",
                                                    ephemeral=True)
            return

        config = ROBBERY_TYPES[self.robbery_type]

        embed = discord.Embed(
            title="🚨 RAPINA ANNULLATA",
            description=f"La rapina al {config['name']} è stata annullata.",
            color=discord.Color.orange()
        )

        embed.add_field(name="👤 Annullata da", value=interaction.user.mention, inline=True)
        embed.add_field(name="⏰ Durata", value=f"{int((time.time() - robbery_data['start_time']) / 60)} minuti",
                        inline=True)
        embed.add_field(name="📋 Motivo", value="Annullamento manuale", inline=True)

        # Rimuovi rapina dalle attive
        del guild_robberies[self.robbery_id]

        # Disabilita bottoni
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)


# ========== COMANDI RAPINE ==========

@bot.command(name='rapine')
async def robberies_menu(ctx):
    """Menu principale delle rapine"""

    embed = discord.Embed(
        title="🏴‍☠️ Sistema Rapine",
        description="Pianifica e coordina rapine in tutta la città",
        color=discord.Color.dark_red()
    )

    embed.add_field(
        name="📋 Regolamento Generale",
        value="• **15 minuti** di attesa tra rapine per fazione\n• **5 minuti** di contrattazione per ostaggio\n• **€50.000** massimo per ostaggio\n• Obbligatorio chiamare la polizia",
        inline=False
    )

    embed.add_field(
        name="🏪 Rapine Piccole",
        value="• 🏪 Minimarket (€100k)\n• 🏬 Suburban (€300k)\n• 🔫 Armeria (€100k + armi)\n• 💃 Vanilla Unicorn (€500k)",
        inline=True
    )

    embed.add_field(
        name="💎 Rapine Grandi",
        value="• 💎 Gioielleria (€800k)\n• 🏦 Banca (€2.5M)\n• 🎰 Casino (€5M)\n• 🚇 Metro (variabile)",
        inline=True
    )

    # Controlla cooldown
    cooldown_status = "🟢 Disponibile"
    if not can_start_robbery(ctx.guild.id):
        last_time = last_robbery_time.get(ctx.guild.id, 0)
        next_allowed = last_time + 900
        cooldown_left = next_allowed - time.time()
        minutes_left = int(cooldown_left // 60)
        cooldown_status = f"🔴 Cooldown: {minutes_left} min"

    embed.add_field(
        name="⏰ Status Rapine",
        value=cooldown_status,
        inline=False
    )

    view = RobberyMainView(ctx.guild, ctx.author)
    await ctx.send(embed=embed, view=view)


@bot.command(name='stop_rapina')
@commands.has_permissions(administrator=True)
async def stop_robbery(ctx, *, robbery_type: str = None):
    """Ferma una rapina attiva (solo admin)"""

    guild_robberies = active_robberies.get(str(ctx.guild.id), {})

    if not guild_robberies:
        await ctx.send("❌ Non ci sono rapine attive da fermare!")
        return

    if robbery_type:
        # Ferma rapina specifica
        robbery_to_stop = None
        for robbery_id, robbery_data in guild_robberies.items():
            if robbery_type.lower() in ROBBERY_TYPES[robbery_data['type']]['name'].lower():
                robbery_to_stop = robbery_id
                break

        if not robbery_to_stop:
            await ctx.send(f"❌ Nessuna rapina attiva trovata per '{robbery_type}'!")
            return

        config = ROBBERY_TYPES[guild_robberies[robbery_to_stop]['type']]
        del guild_robberies[robbery_to_stop]

        embed = discord.Embed(
            title="🛑 Rapina Fermata",
            description=f"La rapina al {config['name']} è stata fermata da un amministratore.",
            color=discord.Color.red()
        )

    else:
        # Ferma tutte le rapine
        count = len(guild_robberies)
        active_robberies[str(ctx.guild.id)] = {}

        embed = discord.Embed(
            title="🛑 Tutte le Rapine Fermate",
            description=f"{count} rapine sono state fermate da un amministratore.",
            color=discord.Color.red()
        )

    embed.add_field(name="👤 Fermata da", value=ctx.author.mention, inline=True)
    embed.add_field(name="🕐 Orario", value=f"<t:{int(time.time())}:F>", inline=True)

    await ctx.send(embed=embed)


@bot.command(name='reset_cooldown_rapine')
@commands.has_permissions(administrator=True)
async def reset_robbery_cooldown(ctx):
    """Reset del cooldown rapine (solo admin)"""

    if ctx.guild.id in last_robbery_time:
        del last_robbery_time[ctx.guild.id]

    embed = discord.Embed(
        title="✅ Cooldown Resettato",
        description="Il cooldown delle rapine è stato resettato. È possibile iniziare una nuova rapina.",
        color=discord.Color.green()
    )

    await ctx.send(embed=embed)


@bot.command(name='rapine_attive')
async def active_robberies_command(ctx):
    """Mostra tutte le rapine attualmente attive"""

    guild_robberies = active_robberies.get(str(ctx.guild.id), {})

    if not guild_robberies:
        embed = discord.Embed(
            title="📭 Nessuna Rapina Attiva",
            description="Non ci sono rapine in corso al momento.",
            color=discord.Color(0x808080)
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title="🚨 Rapine Attive",
        description=f"Rapine attualmente in corso: **{len(guild_robberies)}**",
        color=discord.Color.orange(),
        timestamp=datetime.utcnow()
    )

    for robbery_id, robbery_data in guild_robberies.items():
        config = ROBBERY_TYPES[robbery_data['type']]

        # Calcola tempo
        elapsed_time = time.time() - robbery_data['start_time']
        elapsed_minutes = int(elapsed_time // 60)

        if robbery_data['end_time'] > 0:
            time_left = max(0, robbery_data['end_time'] - time.time())
            minutes_left = int(time_left // 60)
            time_status = f"⏱️ {minutes_left} min rimanenti"
        else:
            time_status = "⏰ Tempo indeterminato"

        embed.add_field(
            name=f"{config['emoji']} {config['name']}",
            value=f"**Leader:** <@{robbery_data['leader_id']}>\n**Durata:** {elapsed_minutes} min\n**Status:** {time_status}\n**Canale:** <#{robbery_data['channel_id']}>",
            inline=True
        )

    # Controlla cooldown
    if not can_start_robbery(ctx.guild.id):
        last_time = last_robbery_time.get(ctx.guild.id, 0)
        next_allowed = last_time + 900
        cooldown_left = next_allowed - time.time()
        minutes_left = int(cooldown_left // 60)

        embed.add_field(
            name="⏰ Prossima Rapina Disponibile",
            value=f"Tra {minutes_left} minuti",
            inline=False
        )
    else:
        embed.add_field(
            name="✅ Nuove Rapine",
            value="Disponibili ora",
            inline=False
        )

    embed.set_footer(text=f"Totale rapine attive: {len(guild_robberies)}")

    await ctx.send(embed=embed)


@bot.command(name='stats_rapine')
@commands.has_permissions(administrator=True)
async def robbery_stats(ctx):
    """Statistiche delle rapine (solo admin)"""

    robberies_data = get_robberies_data()
    guild_data = robberies_data.get(str(ctx.guild.id), {})

    embed = discord.Embed(
        title="📊 Statistiche Rapine",
        description="Statistiche complete del sistema rapine",
        color=discord.Color.blue()
    )

    # Statistiche generali
    total_robberies = guild_data.get('total_robberies', 0)
    successful_robberies = guild_data.get('successful_robberies', 0)
    total_earnings = guild_data.get('total_earnings', 0)

    success_rate = (successful_robberies / total_robberies * 100) if total_robberies > 0 else 0

    embed.add_field(name="📈 Rapine Totali", value=total_robberies, inline=True)
    embed.add_field(name="✅ Rapine Riuscite", value=successful_robberies, inline=True)
    embed.add_field(name="📊 Tasso di Successo", value=f"{success_rate:.1f}%", inline=True)
    embed.add_field(name="💰 Guadagni Totali", value=f"€{total_earnings:,}", inline=False)

    # Rapine attive
    guild_robberies = active_robberies.get(str(ctx.guild.id), {})
    embed.add_field(name="🚨 Rapine Attive", value=len(guild_robberies), inline=True)

    # Cooldown
    cooldown_status = "✅ Disponibile" if can_start_robbery(ctx.guild.id) else "🔴 In cooldown"
    embed.add_field(name="⏰ Status", value=cooldown_status, inline=True)

    # Statistiche per tipo
    if 'robbery_types' in guild_data:
        types_text = ""
        for robbery_type, count in guild_data['robbery_types'].items():
            config = ROBBERY_TYPES.get(robbery_type, {})
            emoji = config.get('emoji', '❓')
            name = config.get('name', robbery_type.title())
            types_text += f"{emoji} {name}: {count}\n"

        embed.add_field(name="📋 Rapine per Tipo", value=types_text or "Nessuna", inline=False)

    await ctx.send(embed=embed)


@bot.command(name='help_rapine')
async def help_robberies(ctx):
    """Guida completa al sistema rapine"""

    embed = discord.Embed(
        title="🏴‍☠️ Guida Sistema Rapine",
        description="Guida completa a tutte le rapine disponibili",
        color=discord.Color.purple()
    )

    embed.add_field(
        name="👤 Comandi Utente",
        value="• `!rapine` - Menu principale rapine\n• `!rapine_attive` - Lista rapine in corso",
        inline=False
    )

    embed.add_field(
        name="👑 Comandi Admin",
        value="• `!stop_rapina [tipo]` - Ferma rapina specifica\n• `!reset_cooldown_rapine` - Reset cooldown\n• `!stats_rapine` - Statistiche complete",
        inline=False
    )

    embed.add_field(
        name="📋 Regole Generali",
        value="• **15 minuti** tra rapine per fazione\n• **5 minuti** contrattazione per ostaggio\n• **€50.000** max per ostaggio\n• Ostaggi falsi = WARN\n• Chiamare sempre la polizia",
        inline=False
    )

    embed.add_field(
        name="🏪 Rapine Piccole (2-4 partecipanti)",
        value="• **Minimarket** - €100k, 5 min, grimaldello\n• **Suburban** - €300k, 10 min, piede di porco\n• **Armeria** - €100k + armi, 5-10 min, sega elettrica\n• **Vanilla** - €500k, 10 min, codice a barre",
        inline=False
    )

    embed.add_field(
        name="💎 Rapine Grandi (5-8 partecipanti)",
        value="• **Gioielleria** - €800k + gioielli, 15 min, sega elettrica\n• **Banca** - €2.5M + cassette, 15 min, trapano\n• **Casino** - €5M diamanti, 20 min, hack/tesserino\n• **Metro** - €10k/persona, tempo variabile, borsone",
        inline=False
    )

    embed.add_field(
        name="🔫 Equipaggiamento",
        value="• **Armi:** Varia per rapina (da pistole a tutte)\n• **Giubbotti:** Consentiti se nell'inventario\n• **Caschi:** Solo per banca e casino\n• **Item:** Ogni rapina richiede strumenti specifici",
        inline=False
    )

    embed.add_field(
        name="👮 Intervento Polizia",
        value="• Rinforzi solo durante inseguimento\n• 1 pattuglia = +2 agenti\n• Risposta obbligatoria alla chiamata\n• Negoziazione ostaggi: 5 min/ostaggio",
        inline=False
    )

    embed.add_field(
        name="💡 Consigli",
        value="• Pianifica sempre il team\n• Assicurati di avere gli item giusti\n• Rispetta i limiti di equipaggiamento\n• Usa /me per le azioni RP\n• Coordina con la squadra",
        inline=False
    )

    await ctx.send(embed=embed)


# ========== COMANDI ADMIN RAPINE ==========

@bot.command(name='set_police_role')
@commands.has_permissions(administrator=True)
async def set_police_role_robbery(ctx, role: discord.Role = None):
    """Imposta il ruolo polizia per le allerte rapine (admin)"""
    global POLICE_ROLE_ID

    if role is None:
        POLICE_ROLE_ID = None
        embed = discord.Embed(
            title="✅ Ruolo Polizia Rimosso",
            description="Il tag automatico della polizia è stato disabilitato.",
            color=discord.Color.green()
        )
    else:
        POLICE_ROLE_ID = role.id
        embed = discord.Embed(
            title="✅ Ruolo Polizia Impostato",
            description=f"La polizia verrà taggata automaticamente: {role.mention}",
            color=discord.Color.green()
        )
        embed.add_field(name="🆔 ID Ruolo", value=f"`{role.id}`", inline=False)

    await ctx.send(embed=embed)


@bot.command(name='clear_rapine_data')
@commands.has_permissions(administrator=True)
async def clear_robberies_data(ctx):
    """Cancella tutti i dati delle rapine (admin)"""

    # Ferma tutte le rapine attive
    guild_robberies = active_robberies.get(str(ctx.guild.id), {})
    active_count = len(guild_robberies)
    active_robberies[str(ctx.guild.id)] = {}

    # Reset cooldown
    if ctx.guild.id in last_robbery_time:
        del last_robbery_time[ctx.guild.id]

    # Cancella dati storici
    robberies_data = get_robberies_data()
    if str(ctx.guild.id) in robberies_data:
        del robberies_data[str(ctx.guild.id)]
        save_robberies_data(robberies_data)

    embed = discord.Embed(
        title="🗑️ Dati Rapine Cancellati",
        description="Tutti i dati delle rapine sono stati resettati.",
        color=discord.Color.orange()
    )

    embed.add_field(name="🚨 Rapine Fermate", value=active_count, inline=True)
    embed.add_field(name="⏰ Cooldown", value="Resettato", inline=True)
    embed.add_field(name="📊 Statistiche", value="Cancellate", inline=True)

    await ctx.send(embed=embed)


# ========== GESTIONE ERRORI RAPINE ==========

@stop_robbery.error
@reset_robbery_cooldown.error
@robbery_stats.error
@set_police_role_robbery.error
@clear_robberies_data.error
async def robbery_admin_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Permessi Insufficienti",
            description="Solo gli amministratori possono usare questo comando!",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)


# ========== INIZIALIZZAZIONE SISTEMA RAPINE ==========

def initialize_robbery_system():
    """Inizializza il sistema rapine"""
    # Crea file base se non esiste
    if not os.path.exists(ROBBERIES_FILE):
        save_data(ROBBERIES_FILE, {})

    print("✅ Sistema rapine inizializzato!")
    print(f"🚨 Ruolo polizia: {'Configurato' if POLICE_ROLE_ID else 'Auto-detect'}")
    print(f"🏴‍☠️ Tipi di rapine: {len(ROBBERY_TYPES)}")


# ========== TASK AUTOMATICI RAPINE ==========

@tasks.loop(minutes=5)
async def cleanup_expired_robberies():
    """Pulisce le rapine scadute automaticamente"""
    try:
        current_time = time.time()

        for guild_id, guild_robberies in list(active_robberies.items()):
            for robbery_id, robbery_data in list(guild_robberies.items()):
                # Controlla se la rapina è scaduta (oltre 2 ore)
                if current_time - robbery_data['start_time'] > 7200:  # 2 ore
                    print(f"Pulizia rapina scaduta: {robbery_id}")
                    del guild_robberies[robbery_id]

    except Exception as e:
        print(f"Errore nella pulizia rapine: {e}")


# ========== INTEGRAZIONE CON ON_READY ==========
# Aggiungi questa riga alla funzione on_ready esistente:
# cleanup_expired_robberies.start()

# ========== INTEGRAZIONE CON MAIN ==========
# Aggiungi questa riga nella sezione di inizializzazione:
# initialize_robbery_system()
# ========== EVENTI ==========

@bot.event
async def on_ready():
    print(f'{bot.user} è online!')



    check_crafting.start()
    check_packaging.start()
    update_market_prices.start()
    reset_daily_stats.start()
    check_weapon_supplier_orders.start()
    cleanup_expired_robberies.start()


# ========== SISTEMA FURTO VEICOLI ==========

@bot.command(name='rubaveicolo', aliases=['rubauto', 'steal'])
async def steal_vehicle(ctx, *, vehicle_type: str = None):
    """Comando per iniziare il furto di un veicolo"""

    if not vehicle_type:
        embed = discord.Embed(
            title="❌ Errore",
            description="Specifica il tipo di veicolo da rubare!\n**Esempio:** `!rubaveicolo Auto sportiva`",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return

    user_id = ctx.author.id

    # Controlla se l'utente ha già un furto attivo
    if user_id in active_thefts:
        embed = discord.Embed(
            title="❌ Furto già attivo",
            description="Hai già un furto di veicolo in corso!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return

    # Cerca il ruolo polizia (prova diversi nomi comuni)
    police_role = None
    role_names = ["Polizia", "polizia", "Police", "police", "POLIZIA", "Cops", "cops"]

    for role_name in role_names:
        police_role = discord.utils.get(ctx.guild.roles, name=role_name)
        if police_role:
            break

    # Se non trova il ruolo, continua comunque senza tag
    police_mention = police_role.mention if police_role else "@Polizia"

    # Embed allerta polizia
    alert_embed = discord.Embed(
        title="🚨 ALLERTA FURTO VEICOLO 🚨",
        color=0xFF0000,
        timestamp=datetime.utcnow()
    )
    alert_embed.add_field(name="👤 Sospetto", value=ctx.author.mention, inline=True)
    alert_embed.add_field(name="🚗 Veicolo", value=vehicle_type, inline=True)
    alert_embed.add_field(name="📍 Posizione", value=ctx.channel.mention, inline=True)
    alert_embed.add_field(name="📊 Status", value="🔍 In attesa di conferma foto", inline=False)
    alert_embed.set_footer(text="Sistema di Sicurezza Automatico")

    # Invia allerta
    if police_role:
        alert_msg = await ctx.send(f"{police_mention} - Furto di veicolo in corso!", embed=alert_embed)
    else:
        alert_msg = await ctx.send("🚨 @════════ • 【F.D.O®】 • ════════ **ALLERTA POLIZIA** - Furto di veicolo in corso!", embed=alert_embed)

    # Richiesta foto
    photo_embed = discord.Embed(
        title="📸 CONFERMA RICHIESTA",
        description=f"{ctx.author.mention}, **invia la foto del veicolo** per confermare l'inizio del furto!",
        color=0xFFA500
    )
    photo_embed.add_field(name="🚗 Veicolo", value=vehicle_type, inline=True)
    photo_embed.add_field(name="⏰ Tempo limite", value="60 secondi", inline=True)
    photo_embed.add_field(name="🔧 Strumento necessario", value="🔑 Grimaldello", inline=True)

    await ctx.send(embed=photo_embed)

    # Funzione per controllare se il messaggio contiene una foto
    def check_photo(message):
        return (message.author == ctx.author and
                message.channel == ctx.channel and
                len(message.attachments) > 0)

    try:
        # Aspetta la foto per 60 secondi
        await bot.wait_for('message', check=check_photo, timeout=60.0)

        # Foto ricevuta, inizia il furto
        success_embed = discord.Embed(
            title="✅ FOTO RICEVUTA",
            description="Foto confermata! Iniziando il furto...",
            color=0x00FF00
        )
        await ctx.send(embed=success_embed)

        # Registra il furto attivo
        active_thefts[user_id] = {
            'vehicle': vehicle_type,
            'channel': ctx.channel,
            'alert_msg': alert_msg,
            'start_time': datetime.utcnow()
        }

        # Inizia il processo di furto
        await start_theft_timer(ctx, vehicle_type, alert_msg)

    except asyncio.TimeoutError:
        # Timeout - nessuna foto ricevuta
        timeout_embed = discord.Embed(
            title="⏰ TEMPO SCADUTO",
            description="Non hai inviato la foto entro 60 secondi. Furto annullato!",
            color=0x808080
        )
        await ctx.send(embed=timeout_embed)

        # Aggiorna l'allerta
        alert_embed.set_field_at(3, name="📊 Status", value="❌ Furto annullato - Timeout", inline=False)
        alert_embed.color = 0x808080
        await alert_msg.edit(embed=alert_embed)


async def start_theft_timer(ctx, vehicle_type, alert_msg):
    """Avvia il timer del furto"""
    user_id = ctx.author.id

    # Timer casuale tra 30 e 90 secondi
    total_time = random.randint(30, 45)
    remaining_time = total_time

    # Embed timer iniziale
    timer_embed = discord.Embed(
        title="🔓 FURTO IN CORSO",
        color=0xFFFF00,
        timestamp=datetime.utcnow()
    )
    timer_embed.add_field(name="👤 Ladro", value=ctx.author.mention, inline=True)
    timer_embed.add_field(name="🚗 Veicolo", value=vehicle_type, inline=True)
    timer_embed.add_field(name="🔧 Strumento", value="🔑 Grimaldello in uso", inline=True)
    timer_embed.add_field(name="⏱️ Tempo rimanente", value=f"**{remaining_time}** secondi", inline=True)
    timer_embed.add_field(name="📊 Possibilità successo", value="**70%**", inline=True)
    timer_embed.add_field(name="⚠️ Status", value="🔄 Scassinando...", inline=True)

    timer_msg = await ctx.send(embed=timer_embed)

    # Countdown ogni 5 secondi
    while remaining_time > 0:
        # Controlla se il furto è ancora attivo
        if user_id not in active_thefts:
            return

        # Aggiorna colore in base al tempo rimanente
        if remaining_time <= 10:
            timer_embed.color = 0xFF4500  # Arancione rosso
        elif remaining_time <= 30:
            timer_embed.color = 0xFF8C00  # Arancione

        # Aggiorna il tempo
        timer_embed.set_field_at(3, name="⏱️ Tempo rimanente", value=f"**{remaining_time}** secondi", inline=True)

        try:
            await timer_msg.edit(embed=timer_embed)
        except discord.NotFound:
            # Messaggio eliminato, ferma il timer
            break
        except discord.HTTPException:
            # Errore di rate limit, continua
            pass

        # Aspetta 5 secondi o meno se il tempo rimanente è minore
        wait_time = min(5, remaining_time)
        await asyncio.sleep(wait_time)
        remaining_time -= wait_time

    # Timer finito, determina il risultato
    if user_id in active_thefts:
        await determine_theft_result(ctx, vehicle_type, alert_msg, timer_msg)


async def determine_theft_result(ctx, vehicle_type, alert_msg, timer_msg):
    """Determina se il furto ha successo o fallisce"""
    user_id = ctx.author.id

    # 70% di successo, 30% di fallimento
    success = random.randint(1, 100) <= 70

    if success:
        # SUCCESSO
        result_embed = discord.Embed(
            title="✅ FURTO RIUSCITO!",
            description=f"🎉 **{ctx.author.mention}** è riuscito a rubare: **{vehicle_type}**",
            color=0x00FF00,
            timestamp=datetime.utcnow()
        )
        result_embed.add_field(name="🎯 Risultato", value="✅ **SUCCESSO**", inline=True)
        result_embed.add_field(name="🔧 Grimaldello", value="🔑 **Intatto**", inline=True)
        result_embed.add_field(name="⚠️ Status", value="🏃 **Scappa prima che arrivi la polizia!**", inline=False)

        # Aggiorna allerta polizia
        alert_embed = alert_msg.embeds[0]
        alert_embed.set_field_at(3, name="📊 Status", value="✅ **FURTO COMPLETATO** - Sospetto in fuga!", inline=False)
        alert_embed.color = 0x00FF00

    else:
        # FALLIMENTO
        result_embed = discord.Embed(
            title="❌ FURTO FALLITO!",
            description=f"💥 **{ctx.author.mention}** ha fallito il furto del veicolo: **{vehicle_type}**",
            color=0xFF0000,
            timestamp=datetime.utcnow()
        )
        result_embed.add_field(name="🎯 Risultato", value="❌ **FALLIMENTO**", inline=True)
        result_embed.add_field(name="🔧 Grimaldello", value="💔 **ROTTO** - Devi comprarne uno nuovo!", inline=True)
        result_embed.add_field(name="⚠️ Conseguenze", value="🚨 **Allarme attivato** - La polizia è stata allertata!",
                               inline=False)

        # Aggiorna allerta polizia
        alert_embed = alert_msg.embeds[0]
        alert_embed.set_field_at(3, name="📊 Status", value="❌ **FURTO FALLITO** - Allarme attivato!", inline=False)
        alert_embed.color = 0xFF0000

    # Aggiorna i messaggi
    try:
        await timer_msg.edit(embed=result_embed)
        await alert_msg.edit(embed=alert_embed)
    except discord.NotFound:
        await ctx.send(embed=result_embed)
    except discord.HTTPException:
        pass

    # Rimuovi il furto dalla lista attivi
    if user_id in active_thefts:
        del active_thefts[user_id]


@bot.command(name='annullafurto', aliases=['cancelfurto'])
@commands.has_permissions(administrator=True)
async def cancel_theft(ctx, member: discord.Member = None):
    """Annulla un furto in corso (solo admin)"""

    if member is None:
        member = ctx.author

    user_id = member.id

    if user_id in active_thefts:
        del active_thefts[user_id]

        embed = discord.Embed(
            title="✅ Furto Annullato",
            description=f"Il furto di **{member.mention}** è stato annullato da un amministratore.",
            color=0x808080
        )
        await ctx.send(embed=embed)
    else:
        embed = discord.Embed(
            title="❌ Nessun furto attivo",
            description=f"**{member.mention}** non ha furti attivi da annullare.",
            color=0xFF0000
        )
        await ctx.send(embed=embed)


@bot.command(name='furtistatus', aliases=['statusfurti', 'theftstatus'])
async def theft_status(ctx):
    """Mostra tutti i furti attivi"""

    if not active_thefts:
        embed = discord.Embed(
            title="📭 Nessun furto attivo",
            description="Non ci sono furti di veicoli in corso al momento.",
            color=0x808080
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title="🚗 FURTI ATTIVI",
        description=f"Ci sono **{len(active_thefts)}** furti in corso:",
        color=0x0099FF,
        timestamp=datetime.utcnow()
    )

    for user_id, theft_data in active_thefts.items():
        user = bot.get_user(user_id)
        if user:
            time_elapsed = (datetime.utcnow() - theft_data['start_time']).seconds

            embed.add_field(
                name=f"👤 {user.display_name}",
                value=f"**Veicolo:** {theft_data['vehicle']}\n**Tempo:** {time_elapsed}s fa\n**Canale:** {theft_data['channel'].mention}",
                inline=True
            )

    embed.set_footer(text=f"Furti totali: {len(active_thefts)}")
    await ctx.send(embed=embed)

# ========== SISTEMA DISTRIBUZIONE DROGA - VIEWS ==========

class DealingSpotView(discord.ui.View):
    def __init__(self, guild, user):
        super().__init__(timeout=300)
        self.guild = guild
        self.user = user

    @discord.ui.button(label='📍 Crea Piazza', style=discord.ButtonStyle.green, emoji='📍')
    async def create_spot(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!", ephemeral=True)
            return
        
        modal = CreateSpotModal(self.guild)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label='🏪 Le Mie Piazze', style=discord.ButtonStyle.blurple, emoji='🏪')
    async def my_spots(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!", ephemeral=True)
            return
        
        dealers = get_dealers()
        guild_dealers = dealers.get(str(self.guild.id), {})
        user_spots = [spot for spot in guild_dealers.values() if spot.get('owner_id') == interaction.user.id]
        
        if not user_spots:
            await interaction.response.send_message("❌ Non hai piazze di spaccio attive!", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🏪 Le Tue Piazze di Spaccio",
            color=discord.Color.blue()
        )
        
        for spot in user_spots:
            status = "🟢 Attivo" if spot.get('active', True) else "🔴 Inattivo"
            members_count = len(spot.get('members', []))
            
            embed.add_field(
                name=f"📍 {spot['location']}",
                value=f"**Status:** {status}\n**Membri:** {members_count}/5\n**Vendite oggi:** {spot.get('daily_sales', 0)}g\n**Creata:** <t:{int(spot['created_at'])}:R>",
                inline=True
            )
        
        view = ManageSpotView(user_spots, self.guild, interaction.user)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='👥 Gestisci Membri', style=discord.ButtonStyle.secondary, emoji='👥')
    async def manage_members(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!", ephemeral=True)
            return
        
        dealers = get_dealers()
        guild_dealers = dealers.get(str(self.guild.id), {})
        user_spots = [spot for spot in guild_dealers.values() if spot.get('owner_id') == interaction.user.id]
        
        if not user_spots:
            await interaction.response.send_message("❌ Non hai piazze di spaccio attive!", ephemeral=True)
            return
        
        view = SpotSelectionView(user_spots, self.guild, interaction.user, "manage_members")
        embed = discord.Embed(
            title="👥 Gestione Membri",
            description="Seleziona la piazza di cui vuoi gestire i membri:",
            color=discord.Color.purple()
        )
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='📊 Mercato', style=discord.ButtonStyle.gray, emoji='📊')
    async def market_info(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!", ephemeral=True)
            return
        
        prices = get_current_prices()
        
        embed = discord.Embed(
            title="📊 Prezzi di Mercato Attuali",
            description="Prezzi per grammo aggiornati ogni ora",
            color=discord.Color.gold()
        )
        
        for substance, price in prices.items():
            if substance in SELLABLE_SUBSTANCES:
                data = SELLABLE_SUBSTANCES[substance]
                base_price = data["base_price"]
                change = ((price - base_price) / base_price) * 100
                
                trend = "📈" if change > 5 else "📉" if change < -5 else "➡️"
                
                embed.add_field(
                    name=f"{data['emoji']} {data['name']}",
                    value=f"**€{price:.2f}/g**\n{trend} {change:+.1f}%",
                    inline=True
                )
        
        embed.set_footer(text="I prezzi cambiano in base all'offerta e alla domanda")
        await interaction.response.send_message(embed=embed, ephemeral=True)


class ManageSpotView(discord.ui.View):
    def __init__(self, spots, guild, user):
        super().__init__(timeout=180)
        self.spots = spots
        self.guild = guild
        self.user = user
        
        # Crea bottoni per ogni piazza (max 3)
        for i, spot in enumerate(spots[:3]):
            button = discord.ui.Button(
                label=f"📍 {spot['location'][:20]}...",
                style=discord.ButtonStyle.secondary,
                custom_id=f"spot_{i}"
            )
            button.callback = self.create_spot_callback(i)
            self.add_item(button)

    def create_spot_callback(self, spot_index):
        async def spot_callback(interaction):
            spot = self.spots[spot_index]
            view = SpotMemberManagementView(spot, self.guild, self.user)
            
            members = spot.get('members', [])
            member_list = []
            
            for member_id in members:
                member = self.guild.get_member(member_id)
                if member:
                    member_list.append(f"• {member.display_name}")
                else:
                    member_list.append(f"• Utente non trovato (ID: {member_id})")
            
            embed = discord.Embed(
                title=f"👥 Gestione Membri - {spot['location']}",
                description=f"**Proprietario:** <@{spot['owner_id']}>\n**Membri attuali:** {len(members)}/5",
                color=discord.Color.blue()
            )
            
            if member_list:
                embed.add_field(
                    name="👥 Membri Attuali",
                    value="\n".join(member_list),
                    inline=False
                )
            else:
                embed.add_field(
                    name="👥 Membri Attuali",
                    value="Nessun membro aggiunto",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        
        return spot_callback


class SpotSelectionView(discord.ui.View):
    def __init__(self, spots, guild, user, action):
        super().__init__(timeout=180)
        self.spots = spots
        self.guild = guild
        self.user = user
        self.action = action
        
        # Crea bottoni per ogni piazza (max 3)
        for i, spot in enumerate(spots[:3]):
            button = discord.ui.Button(
                label=f"📍 {spot['location'][:25]}",
                style=discord.ButtonStyle.secondary,
                custom_id=f"spot_{i}"
            )
            button.callback = self.create_spot_callback(i)
            self.add_item(button)

    def create_spot_callback(self, spot_index):
        async def spot_callback(interaction):
            spot = self.spots[spot_index]
            
            if self.action == "manage_members":
                view = SpotMemberManagementView(spot, self.guild, self.user)
                
                members = spot.get('members', [])
                member_list = []
                
                for member_id in members:
                    member = self.guild.get_member(member_id)
                    if member:
                        member_list.append(f"• {member.display_name}")
                    else:
                        member_list.append(f"• Utente non trovato (ID: {member_id})")
                
                embed = discord.Embed(
                    title=f"👥 Gestione Membri - {spot['location']}",
                    description=f"**Proprietario:** <@{spot['owner_id']}>\n**Membri attuali:** {len(members)}/5",
                    color=discord.Color.blue()
                )
                
                if member_list:
                    embed.add_field(
                        name="👥 Membri Attuali",
                        value="\n".join(member_list),
                        inline=False
                    )
                else:
                    embed.add_field(
                        name="👥 Membri Attuali",
                        value="Nessun membro aggiunto",
                        inline=False
                    )
                
                await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        
        return spot_callback


class SpotMemberManagementView(discord.ui.View):
    def __init__(self, spot, guild, user):
        super().__init__(timeout=300)
        self.spot = spot
        self.guild = guild
        self.user = user

    @discord.ui.button(label='➕ Aggiungi Membro', style=discord.ButtonStyle.green, emoji='➕')
    async def add_member(self, interaction: discord.Interaction, button: discord.ui.Button):
        members = self.spot.get('members', [])
        if len(members) >= 5:
            await interaction.response.send_message("❌ Hai già raggiunto il limite massimo di 5 membri!", ephemeral=True)
            return
        
        modal = AddMemberModal(self.spot, self.guild)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label='➖ Rimuovi Membro', style=discord.ButtonStyle.red, emoji='➖')
    async def remove_member(self, interaction: discord.Interaction, button: discord.ui.Button):
        members = self.spot.get('members', [])
        if not members:
            await interaction.response.send_message("❌ Non ci sono membri da rimuovere!", ephemeral=True)
            return
        
        view = RemoveMemberView(self.spot, self.guild, members)
        
        member_list = []
        for member_id in members:
            member = self.guild.get_member(member_id)
            if member:
                member_list.append(f"• {member.display_name}")
            else:
                member_list.append(f"• Utente non trovato (ID: {member_id})")
        
        embed = discord.Embed(
            title="➖ Rimuovi Membro",
            description="Seleziona il membro da rimuovere dalla piazza:",
            color=discord.Color.red()
        )
        embed.add_field(
            name="👥 Membri Attuali",
            value="\n".join(member_list),
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='📋 Lista Completa', style=discord.ButtonStyle.gray, emoji='📋')
    async def full_list(self, interaction: discord.Interaction, button: discord.ui.Button):
        members = self.spot.get('members', [])
        
        embed = discord.Embed(
            title=f"📋 Lista Completa - {self.spot['location']}",
            color=discord.Color.blue()
        )
        
        # Proprietario
        owner = self.guild.get_member(self.spot['owner_id'])
        embed.add_field(
            name="👑 Proprietario",
            value=f"{owner.display_name if owner else 'Utente non trovato'}",
            inline=False
        )
        
        # Membri
        if members:
            member_list = []
            for i, member_id in enumerate(members, 1):
                member = self.guild.get_member(member_id)
                if member:
                    member_list.append(f"{i}. {member.display_name}")
                else:
                    member_list.append(f"{i}. Utente non trovato (ID: {member_id})")
            
            embed.add_field(
                name=f"👥 Membri ({len(members)}/5)",
                value="\n".join(member_list),
                inline=False
            )
        else:
            embed.add_field(
                name="👥 Membri (0/5)",
                value="Nessun membro aggiunto",
                inline=False
            )
        
        # Statistiche
        embed.add_field(
            name="📊 Statistiche",
            value=f"**Vendite oggi:** {self.spot.get('daily_sales', 0)}g\n**Vendite totali:** {self.spot.get('total_sales', 0)}g\n**Heat Level:** {self.spot.get('heat_level', 0)}",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


class AddMemberModal(discord.ui.Modal):
    def __init__(self, spot, guild):
        super().__init__(title="Aggiungi Membro alla Piazza")
        self.spot = spot
        self.guild = guild

    member_input = discord.ui.TextInput(
        label='Nome utente o ID',
        placeholder='Scrivi il nome utente o incolla l\'ID Discord...',
        min_length=1,
        max_length=50,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        input_value = self.member_input.value.strip()
        
        # Cerca il membro
        member = None
        
        # Prova prima per ID
        if input_value.isdigit():
            member = self.guild.get_member(int(input_value))
        
        # Se non trovato, cerca per nome
        if not member:
            member = discord.utils.find(
                lambda m: m.display_name.lower() == input_value.lower() or 
                         m.name.lower() == input_value.lower(),
                self.guild.members
            )
        
        if not member:
            embed = discord.Embed(
                title="❌ Utente Non Trovato",
                description=f"Non riesco a trovare l'utente **{input_value}** in questo server.",
                color=discord.Color.red()
            )
            embed.add_field(
                name="💡 Suggerimenti",
                value="• Assicurati che l'utente sia nel server\n• Prova con l'ID Discord\n• Controlla l'ortografia del nome",
                inline=False
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Controlla se è il proprietario
        if member.id == self.spot['owner_id']:
            await interaction.response.send_message("❌ Non puoi aggiungere te stesso come membro!", ephemeral=True)
            return
        
        # Controlla se è già un membro
        members = self.spot.get('members', [])
        if member.id in members:
            await interaction.response.send_message(f"❌ **{member.display_name}** è già un membro di questa piazza!", ephemeral=True)
            return
        
        # Controlla limite
        if len(members) >= 5:
            await interaction.response.send_message("❌ Hai già raggiunto il limite massimo di 5 membri!", ephemeral=True)
            return
        
        # Aggiungi il membro
        members.append(member.id)
        self.spot['members'] = members
        
        # Salva nel database
        dealers = get_dealers()
        guild_dealers = dealers.get(str(self.guild.id), {})
        guild_dealers[self.spot['id']] = self.spot
        dealers[str(self.guild.id)] = guild_dealers
        save_dealers(dealers)
        
        embed = discord.Embed(
            title="✅ Membro Aggiunto!",
            description=f"**{member.display_name}** è stato aggiunto alla piazza!",
            color=discord.Color.green()
        )
        embed.add_field(
            name="📍 Piazza",
            value=self.spot['location'],
            inline=True
        )
        embed.add_field(
            name="👥 Membri Totali",
            value=f"{len(members)}/5",
            inline=True
        )
        embed.add_field(
            name="💡 Nota",
            value=f"{member.display_name} può ora usare `!disponibile` in questa piazza!",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


class RemoveMemberView(discord.ui.View):
    def __init__(self, spot, guild, members):
        super().__init__(timeout=180)
        self.spot = spot
        self.guild = guild
        self.members = members
        
        # Crea bottoni per ogni membro (max 5)
        for i, member_id in enumerate(members[:5]):
            member = guild.get_member(member_id)
            button = discord.ui.Button(
                label=f"➖ {member.display_name if member else f'ID: {member_id}'}",
                style=discord.ButtonStyle.red,
                custom_id=f"remove_{i}"
            )
            button.callback = self.create_remove_callback(i, member_id)
            self.add_item(button)

    def create_remove_callback(self, index, member_id):
        async def remove_callback(interaction):
            member = self.guild.get_member(member_id)
            member_name = member.display_name if member else f"ID: {member_id}"
            
            # Rimuovi il membro
            self.spot['members'].remove(member_id)
            
            # Salva nel database
            dealers = get_dealers()
            guild_dealers = dealers.get(str(self.guild.id), {})
            guild_dealers[self.spot['id']] = self.spot
            dealers[str(self.guild.id)] = guild_dealers
            save_dealers(dealers)
            
            embed = discord.Embed(
                title="✅ Membro Rimosso!",
                description=f"**{member_name}** è stato rimosso dalla piazza!",
                color=discord.Color.green()
            )
            embed.add_field(
                name="📍 Piazza",
                value=self.spot['location'],
                inline=True
            )
            embed.add_field(
                name="👥 Membri Rimasti",
                value=f"{len(self.spot['members'])}/5",
                inline=True
            )
            
            # Disabilita tutti i bottoni
            for item in self.children:
                item.disabled = True
            
            await interaction.response.edit_message(embed=embed, view=self)
        
        return remove_callback


class CreateSpotModal(discord.ui.Modal):
    def __init__(self, guild):
        super().__init__(title="Crea Piazza di Spaccio")
        self.guild = guild

    location = discord.ui.TextInput(
        label='Posizione della piazza',
        placeholder='Es: Parcheggio del centro commerciale, Parco vicino alla scuola...',
        min_length=10,
        max_length=100,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        dealers = get_dealers()
        guild_dealers = dealers.get(str(self.guild.id), {})
        
        # Controlla limite piazze per utente (max 3)
        user_spots = [spot for spot in guild_dealers.values() if spot.get('owner_id') == interaction.user.id]
        if len(user_spots) >= 3:
            await interaction.response.send_message("❌ Puoi avere massimo 3 piazze di spaccio attive!", ephemeral=True)
            return
        
        # Crea la piazza
        spot_id = f"{interaction.user.id}_{int(time.time())}"
        spot_data = {
            "id": spot_id,
            "owner_id": interaction.user.id,
            "owner_name": interaction.user.display_name,
            "location": self.location.value,
            "created_at": time.time(),
            "active": True,
            "daily_sales": 0,
            "total_sales": 0,
            "heat_level": 0,  # Livello di "calore" poliziesco
            "members": []  # Lista dei membri (max 5)
        }
        
        guild_dealers[spot_id] = spot_data
        dealers[str(self.guild.id)] = guild_dealers
        save_dealers(dealers)
        
        embed = discord.Embed(
            title="✅ Piazza Creata!",
            description=f"La tua piazza di spaccio è stata creata con successo!",
            color=discord.Color.green()
        )
        embed.add_field(name="📍 Posizione", value=self.location.value, inline=False)
        embed.add_field(name="💡 Prossimi Passi", value="• Usa `!disponibile` per iniziare a ricevere offerte\n• Usa `!piazze` → 👥 Gestisci Membri per invitare fino a 5 persone!", inline=False)
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


class RetailDealingView(discord.ui.View):
    def __init__(self, guild, user):
        super().__init__(timeout=300)
        self.guild = guild
        self.user = user

    @discord.ui.button(label='🟢 Disponibile', style=discord.ButtonStyle.green, emoji='🟢')
    async def go_available(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!", ephemeral=True)
            return
        
        # Controlla se ha piazze attive (proprietario o membro)
        dealers = get_dealers()
        guild_dealers = dealers.get(str(self.guild.id), {})
        
        # Piazze dove l'utente è proprietario
        owner_spots = [spot for spot in guild_dealers.values() if spot.get('owner_id') == interaction.user.id and spot.get('active')]
        
        # Piazze dove l'utente è membro
        member_spots = [spot for spot in guild_dealers.values() if interaction.user.id in spot.get('members', []) and spot.get('active')]
        
        # Tutte le piazze accessibili
        user_spots = owner_spots + member_spots
        
        if not user_spots:
            await interaction.response.send_message("❌ Non hai accesso a nessuna piazza di spaccio attiva! Crea una piazza con `!piazze` o chiedi di essere aggiunto a una esistente.", ephemeral=True)
            return
        
        # Genera offerta casuale
        await self.generate_random_offer(interaction, user_spots)

    async def generate_random_offer(self, interaction, user_spots):
        """Genera un'offerta casuale da un NPC"""
        
        # Seleziona sostanza casuale
        substance = random.choice(list(SELLABLE_SUBSTANCES.keys()))
        substance_data = SELLABLE_SUBSTANCES[substance]
        
        # Seleziona quantità (1-20g per vendita al dettaglio)
        quantity = random.randint(1, 20)
        
        # Calcola prezzo con variazione casuale ±10%
        current_prices = get_current_prices()
        base_price = current_prices[substance]
        price_variation = random.uniform(0.9, 1.1)
        final_price = base_price * price_variation * quantity
        
        # Seleziona nome NPC casuale
        npc_name = random.choice(NPC_NAMES)
        
        # Seleziona piazza casuale dell'utente
        selected_spot = random.choice(user_spots)
        
        embed = discord.Embed(
            title="📱 Nuova Offerta!",
            description=f"Hai ricevuto un'offerta da un potenziale cliente!",
            color=discord.Color.orange()
        )
        embed.add_field(name="👤 Cliente", value=npc_name, inline=True)
        embed.add_field(name="📍 Posizione", value=f"{selected_spot['location']}\n👑 Proprietario: <@{selected_spot['owner_id']}>", inline=True)
        embed.add_field(name=f"{substance_data['emoji']} Richiesta", value=f"{quantity}g di {substance_data['name']}", inline=True)
        embed.add_field(name="💰 Offerta", value=f"€{final_price:.2f}", inline=True)
        embed.add_field(name="💵 Prezzo/g", value=f"€{final_price/quantity:.2f}", inline=True)
        embed.add_field(name="📊 Prezzo Mercato", value=f"€{base_price:.2f}/g", inline=True)
        
        # Calcola se è un buon affare
        profit_margin = ((final_price/quantity) / base_price - 1) * 100
        if profit_margin > 5:
            embed.add_field(name="📈 Valutazione", value="🟢 **Buon affare!**", inline=False)
        elif profit_margin < -5:
            embed.add_field(name="📈 Valutazione", value="🔴 **Sottocosto**", inline=False)
        else:
            embed.add_field(name="📈 Valutazione", value="🟡 **Prezzo equo**", inline=False)
        
        view = OfferResponseView(substance, quantity, final_price, npc_name, selected_spot, self.guild)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


class OfferResponseView(discord.ui.View):
    def __init__(self, substance, quantity, price, npc_name, spot, guild):
        super().__init__(timeout=60)
        self.substance = substance
        self.quantity = quantity
        self.price = price
        self.npc_name = npc_name
        self.spot = spot
        self.guild = guild

    @discord.ui.button(label='✅ Accetta', style=discord.ButtonStyle.green, emoji='✅')
    async def accept_offer(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Simula successo della vendita (85% di successo)
        success = random.randint(1, 100) <= 85
        
        if success:
            # Vendita riuscita
            embed = discord.Embed(
                title="✅ Vendita Completata!",
                description=f"Hai venduto con successo {self.quantity}g di {SELLABLE_SUBSTANCES[self.substance]['name']} a **{self.npc_name}**!",
                color=discord.Color.green()
            )
            embed.add_field(name="💰 Guadagno", value=f"€{self.price:.2f}", inline=True)
            embed.add_field(name="📍 Posizione", value=self.spot['location'], inline=True)
            
            # Aggiorna statistiche
            self.update_sales_stats(interaction.user.id)
            
        else:
            # Vendita fallita
            reasons = [
                "Il cliente si è insospettito ed è scappato",
                "È arrivata una pattuglia di polizia nella zona",
                "Il cliente non aveva abbastanza soldi",
                "Il cliente ha cambiato idea all'ultimo momento",
                "C'erano troppi testimoni nella zona"
            ]
            reason = random.choice(reasons)
            
            embed = discord.Embed(
                title="❌ Vendita Fallita!",
                description=f"La vendita a **{self.npc_name}** è fallita!",
                color=discord.Color.red()
            )
            embed.add_field(name="🚫 Motivo", value=reason, inline=False)
            embed.add_field(name="⚠️ Conseguenze", value="Aumentato il livello di attenzione nella zona", inline=False)
            
            # Aumenta heat level della piazza
            dealers = get_dealers()
            guild_dealers = dealers.get(str(self.guild.id), {})
            if self.spot['id'] in guild_dealers:
                guild_dealers[self.spot['id']]['heat_level'] += 1
                dealers[str(self.guild.id)] = guild_dealers
                save_dealers(dealers)
        
        # Disabilita bottoni
        for item in self.children:
            item.disabled = True
        
        # Prova prima edit_message, se fallisce usa followup
        try:
            await interaction.response.edit_message(embed=embed, view=self)
        except discord.InteractionResponded:
            await interaction.edit_original_response(embed=embed, view=self)
        except Exception as e:
            print(f"Errore nell'accettare offerta: {e}")
            await interaction.followup.send(embed=embed, ephemeral=True)

    @discord.ui.button(label='❌ Rifiuta', style=discord.ButtonStyle.red, emoji='❌')
    async def decline_offer(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="❌ Offerta Rifiutata",
            description=f"Hai rifiutato l'offerta di **{self.npc_name}**.",
            color=discord.Color(0x808080)
        )
        embed.add_field(name="💡 Suggerimento", value="Usa di nuovo `!disponibile` per ricevere nuove offerte!", inline=False)
        
        # Disabilita bottoni
        for item in self.children:
            item.disabled = True
        
        # Prova prima edit_message, se fallisce usa followup
        try:
            await interaction.response.edit_message(embed=embed, view=self)
        except discord.InteractionResponded:
            await interaction.edit_original_response(embed=embed, view=self)
        except Exception as e:
            print(f"Errore nel rifiutare offerta: {e}")
            await interaction.followup.send(embed=embed, ephemeral=True)

    def update_sales_stats(self, user_id):
        """Aggiorna le statistiche di vendita"""
        sales_data = get_sales_data()
        current_hour = int(time.time() // 3600)
        
        # Aggiorna vendite per sostanza e ora
        if self.substance not in sales_data:
            sales_data[self.substance] = {}
        
        if str(current_hour) not in sales_data[self.substance]:
            sales_data[self.substance][str(current_hour)] = 0
        
        sales_data[self.substance][str(current_hour)] += self.quantity
        
        # Aggiorna statistiche piazza
        dealers = get_dealers()
        guild_dealers = dealers.get(str(self.guild.id), {})
        if self.spot['id'] in guild_dealers:
            guild_dealers[self.spot['id']]['daily_sales'] += self.quantity
            guild_dealers[self.spot['id']]['total_sales'] += self.quantity
            dealers[str(self.guild.id)] = guild_dealers
            save_dealers(dealers)
        
        save_sales_data(sales_data)


class WholesaleView(discord.ui.View):
    def __init__(self, guild, user):
        super().__init__(timeout=300)
        self.guild = guild
        self.user = user

    @discord.ui.button(label='🏪 Cerca Locali', style=discord.ButtonStyle.blurple, emoji='🏪')
    async def find_venues(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!", ephemeral=True)
            return
        
        # Genera 2-4 locali casuali interessati
        num_venues = random.randint(2, 4)
        available_venues = []
        
        for _ in range(num_venues):
            venue_type = random.choice(list(VENUE_TYPES.keys()))
            venue_data = VENUE_TYPES[venue_type]
            
            # Seleziona sostanza preferita
            preferred_substance = random.choice(venue_data['preferred_substances'])
            
            # Calcola quantità richiesta
            min_order = venue_data['min_order']
            max_order = venue_data['max_order']
            quantity = random.randint(min_order, max_order)
            
            # Calcola prezzo (ridotto per vendita all'ingrosso)
            current_prices = get_current_prices()
            base_price = current_prices[preferred_substance]
            wholesale_price = base_price * venue_data['price_modifier'] * quantity
            
            # Nome locale casuale
            venue_name = f"{venue_data['name']} '{random.choice(['Golden', 'Royal', 'Elite', 'Premium', 'Luxury', 'Diamond'])}{random.choice(['', ' Palace', ' Club', ' Lounge'])}"
            
            available_venues.append({
                'name': venue_name,
                'type': venue_data,
                'substance': preferred_substance,
                'quantity': quantity,
                'price': wholesale_price,
                'contact': random.choice(NPC_NAMES)
            })
        
        embed = discord.Embed(
            title="🏪 Locali Interessati",
            description="Ecco i locali attualmente interessati all'acquisto:",
            color=discord.Color.blue()
        )
        
        for i, venue in enumerate(available_venues, 1):
            substance_data = SELLABLE_SUBSTANCES[venue['substance']]
            price_per_g = venue['price'] / venue['quantity']
            
            embed.add_field(
                name=f"{venue['type']['emoji']} {venue['name']}",
                value=f"**Contatto:** {venue['contact']}\n**Richiesta:** {venue['quantity']}g di {substance_data['name']}\n**Offerta:** €{venue['price']:.2f} (€{price_per_g:.2f}/g)\n**Tipo:** {venue['type']['name']}",
                inline=True
            )
        
        view = VenueSelectionView(available_venues, self.guild)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


class VenueSelectionView(discord.ui.View):
    def __init__(self, venues, guild):
        super().__init__(timeout=180)
        self.venues = venues
        self.guild = guild
        
        # Crea un bottone per ogni locale (max 4)
        for i, venue in enumerate(venues[:4]):
            button = discord.ui.Button(
                label=f"{venue['type']['emoji']} {venue['name'][:20]}...",
                style=discord.ButtonStyle.secondary,
                custom_id=f"venue_{i}"
            )
            button.callback = self.create_venue_callback(i)
            self.add_item(button)

    def create_venue_callback(self, venue_index):
        async def venue_callback(interaction):
            venue = self.venues[venue_index]
            
            embed = discord.Embed(
                title=f"🤝 Negoziazione - {venue['name']}",
                description=f"Confermi la vendita a **{venue['contact']}**?",
                color=discord.Color.orange()
            )
            
            substance_data = SELLABLE_SUBSTANCES[venue['substance']]
            
            embed.add_field(name="🏪 Locale", value=f"{venue['type']['emoji']} {venue['type']['name']}", inline=True)
            embed.add_field(name="👤 Contatto", value=venue['contact'], inline=True)
            embed.add_field(name="📦 Quantità", value=f"{venue['quantity']}g", inline=True)
            embed.add_field(name=f"{substance_data['emoji']} Sostanza", value=substance_data['name'], inline=True)
            embed.add_field(name="💰 Totale", value=f"€{venue['price']:.2f}", inline=True)
            embed.add_field(name="💵 Prezzo/g", value=f"€{venue['price']/venue['quantity']:.2f}", inline=True)
            
            view = WholesaleConfirmView(venue, self.guild)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        
        return venue_callback


class WholesaleConfirmView(discord.ui.View):
    def __init__(self, venue, guild):
        super().__init__(timeout=60)
        self.venue = venue
        self.guild = guild

    @discord.ui.button(label='✅ Conferma Vendita', style=discord.ButtonStyle.green, emoji='✅')
    async def confirm_sale(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Simula successo della vendita (90% di successo per vendite all'ingrosso)
        success = random.randint(1, 100) <= 90
        
        if success:
            embed = discord.Embed(
                title="✅ Vendita All'Ingrosso Completata!",
                description=f"Hai venduto con successo {self.venue['quantity']}g di {SELLABLE_SUBSTANCES[self.venue['substance']]['name']} a **{self.venue['name']}**!",
                color=discord.Color.green()
            )
            embed.add_field(name="💰 Guadagno", value=f"€{self.venue['price']:.2f}", inline=True)
            embed.add_field(name="👤 Contatto", value=self.venue['contact'], inline=True)
            embed.add_field(name="🏪 Locale", value=f"{self.venue['type']['emoji']} {self.venue['type']['name']}", inline=True)
            
            # Aggiorna statistiche vendite
            self.update_wholesale_stats(interaction.user.id)
            
        else:
            reasons = [
                "Il locale ha avuto problemi con la polizia",
                "Il proprietario ha cambiato idea all'ultimo momento",
                "Sono emersi problemi di pagamento",
                "Il locale è stato chiuso temporaneamente",
                "Il contatto non si è presentato all'appuntamento"
            ]
            reason = random.choice(reasons)
            
            embed = discord.Embed(
                title="❌ Vendita Fallita!",
                description=f"La vendita a **{self.venue['name']}** è fallita!",
                color=discord.Color.red()
            )
            embed.add_field(name="🚫 Motivo", value=reason, inline=False)
            embed.add_field(name="💡 Suggerimento", value="Riprova più tardi o cerca altri locali", inline=False)
        
        # Disabilita bottoni
        for item in self.children:
            item.disabled = True
        
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label='❌ Annulla', style=discord.ButtonStyle.red, emoji='❌')
    async def cancel_sale(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="❌ Vendita Annullata",
            description="Hai annullato la negoziazione.",
            color=discord.Color(0x808080)
        )
        
        # Disabilita bottoni
        for item in self.children:
            item.disabled = True
        
        await interaction.response.edit_message(embed=embed, view=self)

    def update_wholesale_stats(self, user_id):
        """Aggiorna le statistiche di vendita all'ingrosso"""
        sales_data = get_sales_data()
        current_hour = int(time.time() // 3600)
        
        # Aggiorna vendite per sostanza e ora
        substance = self.venue['substance']
        if substance not in sales_data:
            sales_data[substance] = {}
        
        if str(current_hour) not in sales_data[substance]:
            sales_data[substance][str(current_hour)] = 0
        
        sales_data[substance][str(current_hour)] += self.venue['quantity']
        save_sales_data(sales_data)

# ========== COMANDI LABORATORI ==========

@bot.command(name='crea_lab')
@commands.has_permissions(administrator=True)
async def create_lab(ctx, nome_lab: str, nome_ruolo: str = None):
    """Crea un nuovo laboratorio con ruolo associato"""
    if nome_ruolo is None:
        nome_ruolo = f"Lab_{nome_lab}"

    labs = get_labs()
    guild_labs = labs.get(str(ctx.guild.id), {})

    if nome_lab in guild_labs:
        await ctx.send(f"❌ Il laboratorio **{nome_lab}** esiste già!")
        return

    # Crea il ruolo se non esiste
    role = discord.utils.get(ctx.guild.roles, name=nome_ruolo)
    if not role:
        try:
            role = await ctx.guild.create_role(
                name=nome_ruolo,
                color=discord.Color.red(),
                reason=f"Ruolo per laboratorio {nome_lab}"
            )
        except discord.Forbidden:
            await ctx.send("❌ Non ho i permessi per creare ruoli!")
            return

    # Salva il lab
    guild_labs[nome_lab] = {
        "level": 1,
        "role_id": role.id,
        "created_at": str(datetime.now()),
        "total_crafts": 0,
        "has_packaging": False,
        "total_packages": 0
    }

    labs[str(ctx.guild.id)] = guild_labs
    save_labs(labs)

    embed = discord.Embed(
        title="🧪 Laboratorio Creato!",
        description=f"**Nome:** {nome_lab}\n**Livello:** 1\n**Ruolo:** {role.mention}",
        color=discord.Color.green()
    )
    embed.add_field(
        name="ℹ️ Informazioni",
        value="I membri con il ruolo associato possono utilizzare questo laboratorio per il crafting.",
        inline=False
    )
    embed.add_field(
        name="🔓 Sostanze Sbloccate (Lv.1)",
        value="• 💊 Cocaina (Tagli Medio e Basso)",
        inline=False
    )

    await ctx.send(embed=embed)


@bot.command(name='labs')
async def list_labs(ctx):
    """Mostra tutti i laboratori del server"""
    labs = get_labs()
    guild_labs = labs.get(str(ctx.guild.id), {})

    if not guild_labs:
        await ctx.send("❌ Non ci sono laboratori in questo server!")
        return

    embed = discord.Embed(
        title="🧪 Laboratori del Server",
        color=discord.Color.blue()
    )

    for lab_name, lab_data in guild_labs.items():
        if lab_name.startswith("PACKAGING_"):
            continue
            
        level = lab_data["level"]
        role = ctx.guild.get_role(lab_data["role_id"])
        role_mention = role.mention if role else "Ruolo eliminato"

        speed_bonus = 10 * level
        output_bonus = 5 * level

        available_count = len(get_available_substances(level))

        field_value = f"**Livello:** {level}/4\n**Ruolo:** {role_mention}\n**Bonus:** +{speed_bonus}% velocità, +{output_bonus}% output\n**Sostanze:** {available_count} disponibili\n**Craft totali:** {lab_data.get('total_crafts', 0)}"
        
        if lab_data.get("has_packaging", False):
            field_value += f"\n**📦 Imbustamento:** ✅ ({lab_data.get('total_packages', 0)} pacchetti)"

        embed.add_field(
            name=f"🏭 {lab_name}",
            value=field_value,
            inline=True
        )

    await ctx.send(embed=embed)

# ========== COMANDI SISTEMA DISTRIBUZIONE DROGA ==========

@bot.command(name='piazze')
async def dealing_spots(ctx):
    """Gestione piazze di spaccio"""
    embed = discord.Embed(
        title="🏪 Gestione Piazze di Spaccio",
        description="Crea e gestisci le tue piazze di spaccio per la vendita al dettaglio",
        color=discord.Color.blue()
    )
    
    embed.add_field(
        name="📍 Cosa sono le Piazze",
        value="Le piazze di spaccio sono location dove puoi vendere droga al dettaglio. Ogni utente può avere massimo 3 piazze attive.",
        inline=False
    )
    
    embed.add_field(
        name="💡 Come Funziona",
        value="1️⃣ Crea una piazza con una location realistica\n2️⃣ Usa `!disponibile` per ricevere offerte\n3️⃣ Accetta o rifiuta le offerte degli NPC",
        inline=False
    )
    
    view = DealingSpotView(ctx.guild, ctx.author)
    await ctx.send(embed=embed, view=view)


@bot.command(name='disponibile')
async def go_available(ctx):
    """Mettiti disponibile per ricevere offerte di acquisto"""
    embed = discord.Embed(
        title="📱 Sistema Vendita al Dettaglio",
        description="Mettiti disponibile per ricevere offerte di acquisto da clienti NPC",
        color=discord.Color.green()
    )
    
    embed.add_field(
        name="💰 Vendita al Dettaglio",
        value="Ricevi offerte per piccole quantità (1-20g) da clienti casuali nelle tue piazze di spaccio.",
        inline=False
    )
    
    view = RetailDealingView(ctx.guild, ctx.author)
    await ctx.send(embed=embed, view=view)


@bot.command(name='ingrosso')
async def wholesale(ctx):
    """Sistema vendita all'ingrosso ai locali"""
    embed = discord.Embed(
        title="🏪 Vendita All'Ingrosso",
        description="Vendi grandi quantità di droga ai proprietari di locali",
        color=discord.Color.purple()
    )
    
    embed.add_field(
        name="🏢 Clienti All'Ingrosso",
        value="Nightclub, bar, strip club, casinò e hotel di lusso sono interessati all'acquisto di grandi quantità.",
        inline=False
    )
    
    embed.add_field(
        name="💼 Vantaggi",
        value="• Vendite di grandi volumi (50-500g)\n• Transazioni più sicure\n• Prezzi stabili ma ridotti\n• Meno rischio di essere scoperti",
        inline=False
    )
    
    view = WholesaleView(ctx.guild, ctx.author)
    await ctx.send(embed=embed, view=view)


@bot.command(name='mercato')
async def market_prices(ctx):
    """Mostra i prezzi attuali del mercato"""
    prices = get_current_prices()
    
    embed = discord.Embed(
        title="📊 Mercato della Droga",
        description="Prezzi attuali per grammo - Aggiornati ogni ora",
        color=discord.Color.gold(),
        timestamp=datetime.utcnow()
    )
    
    # Dividi sostanze in due colonne
    substances = list(SELLABLE_SUBSTANCES.items())
    mid_point = len(substances) // 2
    
    # Prima colonna
    column1_text = ""
    for substance_key, substance_data in substances[:mid_point]:
        current_price = prices.get(substance_key, substance_data['base_price'])
        base_price = substance_data['base_price']
        change = ((current_price - base_price) / base_price) * 100
        trend = "📈" if change > 0 else "📉" if change < 0 else "➡️"
        
        column1_text += f"{substance_data['emoji']} **{substance_data['name']}**\n"
        column1_text += f"€{current_price:.2f}/g {trend} {change:+.1f}%\n\n"
    
    # Seconda colonna
    column2_text = ""
    for substance_key, substance_data in substances[mid_point:]:
        current_price = prices.get(substance_key, substance_data['base_price'])
        base_price = substance_data['base_price']
        change = ((current_price - base_price) / base_price) * 100
        trend = "📈" if change > 0 else "📉" if change < 0 else "➡️"
        
        column2_text += f"{substance_data['emoji']} **{substance_data['name']}**\n"
        column2_text += f"€{current_price:.2f}/g {trend} {change:+.1f}%\n\n"
    
    embed.add_field(name="💊 Sostanze (1/2)", value=column1_text, inline=True)
    embed.add_field(name="💊 Sostanze (2/2)", value=column2_text, inline=True)
    
    embed.add_field(
        name="📈 Legenda",
        value="📈 Prezzo in aumento\n📉 Prezzo in calo\n➡️ Prezzo stabile",
        inline=False
    )
    
    embed.set_footer(text="I prezzi cambiano ogni ora in base alle vendite")
    await ctx.send(embed=embed)


@bot.command(name='statistiche_droga', aliases=['stats_droga'])
async def drug_stats(ctx):
    """Mostra statistiche personali delle vendite"""
    dealers = get_dealers()
    guild_dealers = dealers.get(str(ctx.guild.id), {})
    
    # Piazze dove l'utente è proprietario
    owner_spots = [spot for spot in guild_dealers.values() if spot.get('owner_id') == ctx.author.id]
    
    # Piazze dove l'utente è membro
    member_spots = [spot for spot in guild_dealers.values() if ctx.author.id in spot.get('members', [])]
    
    if not owner_spots and not member_spots:
        await ctx.send("❌ Non hai accesso a nessuna piazza di spaccio! Usa `!piazze` per crearne una o chiedi di essere aggiunto a una esistente.")
        return
    
    embed = discord.Embed(
        title=f"📊 Statistiche di {ctx.author.display_name}",
        color=discord.Color.blue(),
        timestamp=datetime.utcnow()
    )
    
    # Statistiche piazze di proprietà
    if owner_spots:
        total_daily_owner = sum(spot.get('daily_sales', 0) for spot in owner_spots)
        total_overall_owner = sum(spot.get('total_sales', 0) for spot in owner_spots)
        
        embed.add_field(name="👑 Piazze di Proprietà", value=f"{len(owner_spots)}/3", inline=True)
        embed.add_field(name="📦 Vendite Oggi (Proprie)", value=f"{total_daily_owner}g", inline=True)
        embed.add_field(name="📊 Vendite Totali (Proprie)", value=f"{total_overall_owner}g", inline=True)
        
        # Dettagli piazze di proprietà
        for i, spot in enumerate(owner_spots, 1):
            heat_level = spot.get('heat_level', 0)
            heat_emoji = "🟢" if heat_level == 0 else "🟡" if heat_level < 3 else "🔴"
            members_count = len(spot.get('members', []))
            
            embed.add_field(
                name=f"👑 Piazza {i} (Proprietario)",
                value=f"**Location:** {spot['location'][:30]}...\n**Vendite oggi:** {spot.get('daily_sales', 0)}g\n**Membri:** {members_count}/5\n**Heat Level:** {heat_emoji} {heat_level}",
                inline=True
            )
    
    # Statistiche piazze dove è membro
    if member_spots:
        embed.add_field(name="👥 Piazze come Membro", value=f"{len(member_spots)}", inline=True)
        
        for i, spot in enumerate(member_spots, 1):
            heat_level = spot.get('heat_level', 0)
            heat_emoji = "🟢" if heat_level == 0 else "🟡" if heat_level < 3 else "🔴"
            
            embed.add_field(
                name=f"👥 Piazza {i} (Membro)",
                value=f"**Location:** {spot['location'][:30]}...\n**Proprietario:** <@{spot['owner_id']}>\n**Vendite oggi:** {spot.get('daily_sales', 0)}g\n**Heat Level:** {heat_emoji} {heat_level}",
                inline=True
            )
    
    embed.set_footer(text="Le statistiche si resettano ogni giorno")
    await ctx.send(embed=embed)


@bot.command(name='membri_piazza')
async def spot_members(ctx, *, location: str = None):
    """Mostra i membri di una specifica piazza"""
    if not location:
        await ctx.send("❌ Specifica la location della piazza!\n**Uso:** `!membri_piazza <parte_della_location>`")
        return
    
    dealers = get_dealers()
    guild_dealers = dealers.get(str(ctx.guild.id), {})
    
    # Cerca piazza per location
    found_spot = None
    for spot in guild_dealers.values():
        if location.lower() in spot.get('location', '').lower():
            found_spot = spot
            break
    
    if not found_spot:
        await ctx.send(f"❌ Nessuna piazza trovata con location contenente '{location}'")
        return
    
    # Controlla se l'utente ha accesso a vedere i membri (proprietario o membro)
    user_has_access = (ctx.author.id == found_spot['owner_id'] or 
                      ctx.author.id in found_spot.get('members', []))
    
    if not user_has_access and not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Non hai accesso alle informazioni di questa piazza!")
        return
    
    embed = discord.Embed(
        title=f"👥 Membri - {found_spot['location']}",
        color=discord.Color.blue()
    )
    
    # Proprietario
    owner = ctx.guild.get_member(found_spot['owner_id'])
    embed.add_field(
        name="👑 Proprietario",
        value=f"{owner.display_name if owner else 'Utente non trovato'}",
        inline=False
    )
    
    # Membri
    members = found_spot.get('members', [])
    if members:
        member_list = []
        for i, member_id in enumerate(members, 1):
            member = ctx.guild.get_member(member_id)
            if member:
                member_list.append(f"{i}. {member.display_name}")
            else:
                member_list.append(f"{i}. Utente non trovato (ID: {member_id})")
        
        embed.add_field(
            name=f"👥 Membri ({len(members)}/5)",
            value="\n".join(member_list),
            inline=False
        )
    else:
        embed.add_field(
            name="👥 Membri (0/5)",
            value="Nessun membro aggiunto",
            inline=False
        )
    
    # Statistiche (solo se è proprietario o admin)
    if ctx.author.id == found_spot['owner_id'] or ctx.author.guild_permissions.administrator:
        embed.add_field(
            name="📊 Statistiche",
            value=f"**Vendite oggi:** {found_spot.get('daily_sales', 0)}g\n**Vendite totali:** {found_spot.get('total_sales', 0)}g\n**Heat Level:** {found_spot.get('heat_level', 0)}",
            inline=False
        )
    
    await ctx.send(embed=embed)


@bot.command(name='le_mie_piazze')
async def my_spots_command(ctx):
    """Mostra tutte le piazze dell'utente (proprietario e membro)"""
    dealers = get_dealers()
    guild_dealers = dealers.get(str(ctx.guild.id), {})
    
    # Piazze dove l'utente è proprietario
    owner_spots = [spot for spot in guild_dealers.values() if spot.get('owner_id') == ctx.author.id]
    
    # Piazze dove l'utente è membro
    member_spots = [spot for spot in guild_dealers.values() if ctx.author.id in spot.get('members', [])]
    
    if not owner_spots and not member_spots:
        await ctx.send("❌ Non hai accesso a nessuna piazza di spaccio! Usa `!piazze` per crearne una.")
        return
    
    embed = discord.Embed(
        title=f"🏪 Piazze di {ctx.author.display_name}",
        color=discord.Color.blue()
    )
    
    # Piazze di proprietà
    if owner_spots:
        owner_text = ""
        for i, spot in enumerate(owner_spots, 1):
            status = "🟢 Attivo" if spot.get('active', True) else "🔴 Inattivo"
            members_count = len(spot.get('members', []))
            owner_text += f"**{i}.** {spot['location'][:40]}...\n"
            owner_text += f"   {status} | Membri: {members_count}/5 | Vendite: {spot.get('daily_sales', 0)}g\n\n"
        
        embed.add_field(
            name=f"👑 Piazze di Proprietà ({len(owner_spots)}/3)",
            value=owner_text,
            inline=False
        )
    
    # Piazze come membro
    if member_spots:
        member_text = ""
        for i, spot in enumerate(member_spots, 1):
            status = "🟢 Attivo" if spot.get('active', True) else "🔴 Inattivo"
            owner = ctx.guild.get_member(spot['owner_id'])
            owner_name = owner.display_name if owner else "Proprietario non trovato"
            member_text += f"**{i}.** {spot['location'][:40]}...\n"
            member_text += f"   {status} | Proprietario: {owner_name} | Vendite: {spot.get('daily_sales', 0)}g\n\n"
        
        embed.add_field(
            name=f"👥 Piazze come Membro ({len(member_spots)})",
            value=member_text,
            inline=False
        )
    
    await ctx.send(embed=embed)


# ========== COMANDI AMMINISTRATORE DISTRIBUZIONE ==========

@bot.command(name='reset_mercato')
@commands.has_permissions(administrator=True)
async def reset_market(ctx):
    """Reset prezzi di mercato ai valori base (solo admin)"""
    prices = {substance: data["base_price"] for substance, data in SELLABLE_SUBSTANCES.items()}
    save_distribution_data(PRICES_FILE, prices)
    
    embed = discord.Embed(
        title="✅ Mercato Resettato",
        description="Tutti i prezzi sono stati riportati ai valori base.",
        color=discord.Color.green()
    )
    await ctx.send(embed=embed)


@bot.command(name='elimina_piazza')
@commands.has_permissions(administrator=True)
async def delete_spot(ctx, user: discord.Member, *, location: str):
    """Elimina una piazza specifica (solo admin)"""
    dealers = get_dealers()
    guild_dealers = dealers.get(str(ctx.guild.id), {})
    
    spot_to_delete = None
    for spot_id, spot_data in guild_dealers.items():
        if spot_data.get('owner_id') == user.id and location.lower() in spot_data.get('location', '').lower():
            spot_to_delete = spot_id
            break
    
    if spot_to_delete:
        del guild_dealers[spot_to_delete]
        dealers[str(ctx.guild.id)] = guild_dealers
        save_dealers(dealers)
        
        embed = discord.Embed(
            title="✅ Piazza Eliminata",
            description=f"La piazza di {user.mention} in '{location}' è stata eliminata.",
            color=discord.Color.green()
        )
    else:
        embed = discord.Embed(
            title="❌ Piazza Non Trovata",
            description=f"Nessuna piazza trovata per {user.mention} con location '{location}'.",
            color=discord.Color.red()
        )
    
    await ctx.send(embed=embed)


@bot.command(name='info_mercato')
@commands.has_permissions(administrator=True)
async def market_info_admin(ctx):
    """Informazioni dettagliate sul mercato (solo admin)"""
    sales_data = get_sales_data()
    current_hour = int(time.time() // 3600)
    
    embed = discord.Embed(
        title="📊 Informazioni Mercato (Admin)",
        description="Statistiche dettagliate del mercato droga",
        color=discord.Color.orange()
    )
    
    total_sales_hour = 0
    for substance, substance_data in SELLABLE_SUBSTANCES.items():
        hour_sales = sales_data.get(substance, {}).get(str(current_hour - 1), 0)
        total_sales_hour += hour_sales
        
        base_demand = substance_data["demand_factor"] * 100
        demand_ratio = hour_sales / base_demand if base_demand > 0 else 0
        
        status = "🔥" if demand_ratio > 1.2 else "📈" if demand_ratio > 1.0 else "📉" if demand_ratio < 0.5 else "➡️"
        
        embed.add_field(
            name=f"{substance_data['emoji']} {substance_data['name']}",
            value=f"Vendite ultima ora: {hour_sales}g\nDomanda base: {base_demand}g\nRatio: {demand_ratio:.2f} {status}",
            inline=True
        )
    
    embed.add_field(
        name="📊 Totali",
        value=f"**Vendite totali ultima ora:** {total_sales_hour}g\n**Prossimo aggiornamento prezzi:** <t:{(current_hour + 1) * 3600}:R>",
        inline=False
    )
    
    await ctx.send(embed=embed)


# ========== COMANDI HELP ==========

@bot.command(name='help_droga')
async def help_drugs(ctx):
    """Guida completa al sistema droga"""
    embed = discord.Embed(
        title="💊 Guida Sistema Distribuzione Droga",
        description="Guida completa a tutti i sistemi di vendita disponibili",
        color=discord.Color.purple()
    )
    
    embed.add_field(
        name="👤 Comandi Utente - Gestione Piazze",
        value="• `!piazze` - Gestisci le tue piazze di spaccio\n• `!le_mie_piazze` - Lista tutte le tue piazze\n• `!membri_piazza <location>` - Vedi membri di una piazza\n• `!statistiche_droga` - Le tue statistiche di vendita",
        inline=False
    )
    
    embed.add_field(
        name="👤 Comandi Utente - Vendita",
        value="• `!disponibile` - Ricevi offerte da clienti NPC\n• `!ingrosso` - Vendi a locali (nightclub, bar, ecc.)\n• `!mercato` - Prezzi attuali del mercato",
        inline=False
    )
    
    embed.add_field(
        name="👑 Comandi Amministratore",
        value="• `!reset_mercato` - Reset prezzi ai valori base\n• `!elimina_piazza @utente <location>` - Elimina piazza\n• `!info_mercato` - Statistiche dettagliate mercato",
        inline=False
    )
    
    embed.add_field(
        name="👥 Sistema Membri Piazze",
        value="• Ogni piazza può avere fino a **5 membri**\n• Proprietario + 5 membri = **6 persone totali**\n• I membri possono usare `!disponibile` nella piazza\n• Solo il proprietario può gestire i membri",
        inline=False
    )
    
    embed.add_field(
        name="💡 Come Iniziare",
        value="1️⃣ Crea piazze con `!piazze`\n2️⃣ Invita membri con 👥 Gestisci Membri\n3️⃣ Usa `!disponibile` per vendita al dettaglio\n4️⃣ Usa `!ingrosso` per grandi volumi\n5️⃣ Monitora prezzi con `!mercato`",
        inline=False
    )
    
    embed.add_field(
        name="📊 Sistema Prezzi",
        value="I prezzi cambiano ogni ora basandosi su:\n• Volume di vendite\n• Domanda vs offerta\n• Fattori di volatilità per sostanza",
        inline=False
    )
    
    embed.set_footer(text="Sistema integrato con il sistema laboratori esistente")
    await ctx.send(embed=embed)


@bot.command(name='help_completo')
async def help_complete(ctx):
    """Guida completa a tutti i sistemi del bot"""
    embed = discord.Embed(
        title="🎮 Guida Completa al crime.net",
        description="Tutti i sistemi e comandi disponibili",
        color=discord.Color.gold()
    )
    
    embed.add_field(
        name="🧪 Sistema Laboratori",
        value="• `!crea_lab <nome>` - Crea laboratorio (admin)\n• `!labs` - Lista laboratori\n• `!lab <nome>` - Accedi al laboratorio\n• `!crafting` - I tuoi crafting attivi",
        inline=False
    )
    
    embed.add_field(
        name="💊 Sistema Distribuzione Droga",
        value="• `!piazze` - Gestisci piazze di spaccio\n• `!disponibile` - Ricevi offerte NPC\n• `!ingrosso` - Vendita all'ingrosso\n• `!mercato` - Prezzi attuali\n• `!le_mie_piazze` - Lista tutte le tue piazze\n• `!membri_piazza <location>` - Vedi membri piazza\n• `!statistiche_droga` - Tue statistiche\n• `!help_droga` - Guida completa droga",
        inline=False
    )
    
    embed.add_field(
        name="🚗 Sistema Furto Veicoli",
        value="• `!rubaveicolo <tipo>` - Inizia furto\n• `!furtistatus` - Furti attivi\n• `!annullafurto @user` - Annulla furto (admin)",
        inline=False
    )
    
    embed.add_field(
        name="👑 Comandi Admin Principali",
        value="• `!reset_mercato` - Reset prezzi droga\n• `!elimina_piazza @user <location>` - Rimuovi piazza\n• `!info_mercato` - Stats mercato dettagliate",
        inline=False
    )

    embed.add_field(
        name="🔫 Sistema Fornitori Armi",
        value="• `!armi` - Gestisci fornitori armi\n• `!ritira_arma` - Ritira ordini\n• `!reputazione_armi` - Reputazione armi\n• `!catalogo_armi` - Catalogo completo\n• `!location_armi` - Location segrete\n• `!help_armi` - Guida completa armi",
        inline=False
    )

    embed.set_footer(text="Usa i comandi help specifici per guide dettagliate")
    await ctx.send(embed=embed)


@bot.command(name='test_comandi')
async def test_commands(ctx):
    """Testa se tutti i comandi sono caricati"""
    embed = discord.Embed(
        title="🔧 Test Comandi",
        description="Verifica dello stato dei comandi",
        color=discord.Color.blue()
    )
    
    # Lista dei comandi principali da testare
    test_commands = [
        'mercato', 'piazze', 'disponibile', 'ingrosso', 
        'statistiche_droga', 'le_mie_piazze', 'membri_piazza',
        'labs', 'rubaveicolo', 'furtistatus'
    ]
    
    loaded_commands = [cmd.name for cmd in bot.commands]
    
    status_text = ""
    for cmd in test_commands:
        status = "✅" if cmd in loaded_commands else "❌"
        status_text += f"{status} `!{cmd}`\n"
    
    embed.add_field(
        name="📋 Stato Comandi",
        value=status_text,
        inline=False
    )
    
    embed.add_field(
        name="📊 Statistiche",
        value=f"**Comandi totali caricati:** {len(loaded_commands)}\n**Comandi testati:** {len(test_commands)}\n**Comandi funzionanti:** {sum(1 for cmd in test_commands if cmd in loaded_commands)}",
        inline=False
    )
    
    await ctx.send(embed=embed)


# ========== TASK AUTOMATICI ==========

@tasks.loop(seconds=30)
async def check_crafting():
    """Controlla i crafting completati"""
    crafting_data = get_crafting()

    for guild_id, guild_crafting in crafting_data.items():
        for user_id, user_crafts in guild_crafting.items():
            completed_crafts = []
            remaining_crafts = []

            for craft in user_crafts:
                if craft["end_time"] <= time.time():
                    completed_crafts.append(craft)
                else:
                    remaining_crafts.append(craft)

            if completed_crafts:
                guild_crafting[user_id] = remaining_crafts

                guild = bot.get_guild(int(guild_id))
                if guild:
                    for craft in completed_crafts:
                        channel = guild.get_channel(craft["channel_id"])
                        user = guild.get_member(int(user_id))

                        if channel and user:
                            substance_name = SUBSTANCES.get(craft['substance'], {}).get('name', craft['substance'].title())

                            embed = discord.Embed(
                                title="✅ Crafting Completato!",
                                description=f"{user.mention}, il tuo crafting è stato completato!",
                                color=discord.Color.green()
                            )
                            embed.add_field(
                                name="📦 Prodotto",
                                value=f"{craft['quantity_output']}x {substance_name}",
                                inline=True
                            )
                            embed.add_field(
                                name="🏭 Laboratorio",
                                value=craft['lab_name'],
                                inline=True
                            )

                            try:
                                await channel.send(embed=embed)
                            except:
                                pass

    save_crafting(crafting_data)


@tasks.loop(seconds=30)
async def check_packaging():
    """Controlla gli imbustamenti completati"""
    packaging_data = get_packaging()

    for guild_id, guild_packaging in packaging_data.items():
        for user_id, user_packages in guild_packaging.items():
            completed_packages = []
            remaining_packages = []

            for package in user_packages:
                if package["end_time"] <= time.time():
                    completed_packages.append(package)
                else:
                    remaining_packages.append(package)

            if completed_packages:
                guild_packaging[user_id] = remaining_packages

                guild = bot.get_guild(int(guild_id))
                if guild:
                    for package in completed_packages:
                        channel = guild.get_channel(package["channel_id"])
                        user = guild.get_member(int(user_id))

                        if channel and user:
                            substance_name = PACKAGING_SUBSTANCES.get(package['substance'], {}).get('name', package['substance'].title())

                            embed = discord.Embed(
                                title="✅ Imbustamento Completato!",
                                description=f"{user.mention}, il tuo imbustamento è stato completato!",
                                color=discord.Color.green()
                            )
                            embed.add_field(
                                name="📦 Prodotto",
                                value=f"{package['output_amount']} bustine di {substance_name} da {package['size']}",
                                inline=True
                            )
                            embed.add_field(
                                name="🏭 Laboratorio",
                                value=package['lab_name'],
                                inline=True
                            )

                            try:
                                await channel.send(embed=embed)
                            except:
                                pass

    save_packaging(packaging_data)


@tasks.loop(hours=1)
async def update_market_prices():
    """Aggiorna i prezzi di mercato ogni ora"""
    try:
        old_prices = get_current_prices().copy()
        new_prices = update_prices()
        
        print(f"[{datetime.now()}] Prezzi aggiornati automaticamente")
        
        # Log dei cambiamenti significativi
        for substance in SELLABLE_SUBSTANCES:
            old_price = old_prices.get(substance, 0)
            new_price = new_prices.get(substance, 0)
            if old_price > 0 and abs(new_price - old_price) / old_price > 0.1:  # Cambio > 10%
                change = ((new_price - old_price) / old_price) * 100
                print(f"  {substance}: €{old_price:.2f} -> €{new_price:.2f} ({change:+.1f}%)")
                
    except Exception as e:
        print(f"Errore nell'aggiornamento prezzi: {e}")


@tasks.loop(hours=24)
async def reset_daily_stats():
    """Reset statistiche giornaliere"""
    try:
        dealers = get_dealers()
        
        for guild_id, guild_dealers in dealers.items():
            for spot_id, spot_data in guild_dealers.items():
                spot_data['daily_sales'] = 0
                # Riduce gradualmente il heat level
                if spot_data.get('heat_level', 0) > 0:
                    spot_data['heat_level'] = max(0, spot_data['heat_level'] - 1)
        
        save_dealers(dealers)
        print(f"[{datetime.now()}] Statistiche giornaliere resettate")
        
    except Exception as e:
        print(f"Errore nel reset statistiche: {e}")


# ========== GESTIONE ERRORI ==========

@cancel_theft.error
async def cancel_theft_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Permessi insufficienti",
            description="Solo gli amministratori possono annullare i furti!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)


@reset_market.error
@delete_spot.error
@market_info_admin.error
async def admin_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Permessi Insufficienti",
            description="Solo gli amministratori possono usare questo comando!",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)


# ========== INIZIALIZZAZIONE SISTEMA DISTRIBUZIONE ==========

def initialize_distribution_system():
    """Inizializza il sistema di distribuzione"""
    # Crea file base se non esistono
    if not os.path.exists(PRICES_FILE):
        initial_prices = {substance: data["base_price"] for substance, data in SELLABLE_SUBSTANCES.items()}
        save_distribution_data(PRICES_FILE, initial_prices)
    
    if not os.path.exists(DEALERS_FILE):
        save_distribution_data(DEALERS_FILE, {})
    
    if not os.path.exists(SALES_FILE):
        save_distribution_data(SALES_FILE, {})
    
    print("✅ Sistema distribuzione inizializzato!")


# ========== SISTEMA FORNITORI ==========

# File per i dati fornitori
SUPPLIERS_FILE = 'suppliers.json'
SUPPLIER_REPUTATION_FILE = 'supplier_reputation.json'
SUPPLIER_ORDERS_FILE = 'supplier_orders.json'

# ID del ruolo richiesto per accedere ai fornitori (modifica qui il tuo ID)
SUPPLIER_ROLE_ID = None  # Imposta qui l'ID del ruolo o lascia None per disabilitare il controllo

# Location di GTA 5 per i fornitori
GTA_LOCATIONS = {
    "docks_south": {
        "name": "Port of Los Santos",
        "description": "Porto commerciale nel sud della città",
        "risk_level": "Basso",
        "emoji": "🚢"
    },
    "sandy_shores": {
        "name": "Sandy Shores Airfield",
        "description": "Aeroporto abbandonato nel deserto",
        "risk_level": "Medio",
        "emoji": "✈️"
    },
    "paleto_bay": {
        "name": "Paleto Bay Docks",
        "description": "Piccolo porto nella baia nord",
        "risk_level": "Basso",
        "emoji": "🌊"
    },
    "los_santos_intl": {
        "name": "Los Santos International",
        "description": "Hangar privato dell'aeroporto principale",
        "risk_level": "Alto",
        "emoji": "🛫"
    },
    "grapeseed": {
        "name": "Grapeseed Farms",
        "description": "Fattoria isolata nelle campagne",
        "risk_level": "Molto Basso",
        "emoji": "🚜"
    },
    "terminal": {
        "name": "Terminal Warehouse",
        "description": "Magazzino industriale al porto",
        "risk_level": "Medio",
        "emoji": "🏭"
    },
    "mount_chiliad": {
        "name": "Mount Chiliad Base",
        "description": "Base segreta sulla montagna",
        "risk_level": "Molto Basso",
        "emoji": "⛰️"
    },
    "lago_zancudo": {
        "name": "Lago Zancudo",
        "description": "Area isolata vicino alla base militare",
        "risk_level": "Alto",
        "emoji": "🎖️"
    }
}

# Configurazione fornitori (dal più accessibile al più esclusivo)
SUPPLIERS_CONFIG = {
    "dealer_locale": {
        "name": "Dealer Locale",
        "emoji": "🏠",
        "description": "Piccolo spacciatore di quartiere con accesso a droghe leggere",
        "min_reputation": 0,
        "max_kg_per_order": 3,
        "location": "grapeseed",
        "specialties": ["marijuana", "hashish"],
        "base_prices": {
            "marijuana": 7200,  # €7.2/g (60% di €12/g al dettaglio)
            "hashish": 9000  # €9/g (60% di €15/g al dettaglio)
        },
        "price_volatility": 0.08,
        "reputation_bonuses": {
            50: {"max_kg": 5, "discount": 0.05},
            100: {"max_kg": 8, "discount": 0.10},
            200: {"max_kg": 12, "discount": 0.15},
            400: {"max_kg": 20, "discount": 0.20}
        }
    },
    "marocchini": {
        "name": "Connessione Marocchina",
        "emoji": "🇲🇦",
        "description": "Rete specializzata in hashish premium e stimolanti base",
        "min_reputation": 50,
        "max_kg_per_order": 4,
        "location": "paleto_bay",
        "specialties": ["hashish_premium"],
        "base_prices": {
            "hashish": 8400,  # €8.4/g (56% di €15/g - sconto per qualità)
            "marijuana": 6720  # €6.72/g (56% di €12/g - sconto per qualità)
        },
        "price_volatility": 0.10,
        "reputation_bonuses": {
            100: {"max_kg": 6, "discount": 0.05},
            200: {"max_kg": 9, "discount": 0.10},
            400: {"max_kg": 15, "discount": 0.15},
            800: {"max_kg": 25, "discount": 0.20}
        }
    },
    "el_cartel": {
        "name": "El Cartel Mexicano",
        "emoji": "🇲🇽",
        "description": "Cartello messicano specializzato in cocaina e crack",
        "min_reputation": 100,
        "max_kg_per_order": 3,
        "location": "docks_south",
        "specialties": ["cocaina", "crack"],
        "base_prices": {
            "cocaina": 48000,  # €48/g (60% di €80/g al dettaglio)
            "crack": 15000  # €15/g (60% di €25/g al dettaglio)
        },
        "price_volatility": 0.15,
        "reputation_bonuses": {
            200: {"max_kg": 5, "discount": 0.05},
            400: {"max_kg": 8, "discount": 0.10},
            800: {"max_kg": 12, "discount": 0.15},
            1500: {"max_kg": 20, "discount": 0.20}
        }
    },
    "bratva_russa": {
        "name": "Bratva Russa",
        "emoji": "🇷🇺",
        "description": "Organizzazione russa con accesso a metanfetamina",
        "min_reputation": 150,
        "max_kg_per_order": 2,
        "location": "sandy_shores",
        "specialties": ["metanfetamina"],
        "base_prices": {
            "metanfetamina": 72000  # €72/g (60% di €120/g al dettaglio)
        },
        "price_volatility": 0.18,
        "reputation_bonuses": {
            300: {"max_kg": 3, "discount": 0.05},
            600: {"max_kg": 5, "discount": 0.10},
            1000: {"max_kg": 8, "discount": 0.15},
            2000: {"max_kg": 12, "discount": 0.20}
        }
    },
    "chimici_olandesi": {
        "name": "Chimici Olandesi",
        "emoji": "🇳🇱",
        "description": "Laboratori high-tech specializzati in MDMA di qualità",
        "min_reputation": 200,
        "max_kg_per_order": 2,
        "location": "los_santos_intl",
        "specialties": ["mdma"],
        "base_prices": {
            "mdma": 27000  # €27/g (60% di €45/g al dettaglio)
        },
        "price_volatility": 0.20,
        "reputation_bonuses": {
            400: {"max_kg": 3, "discount": 0.05},
            800: {"max_kg": 5, "discount": 0.10},
            1500: {"max_kg": 8, "discount": 0.15},
            2500: {"max_kg": 12, "discount": 0.20}
        }
    },
    "triadi_hong_kong": {
        "name": "Triadi di Hong Kong",
        "emoji": "🇭🇰",
        "description": "Triadi con controllo delle rotte asiatiche - eroina premium",
        "min_reputation": 300,
        "max_kg_per_order": 2,
        "location": "terminal",
        "specialties": ["eroina"],
        "base_prices": {
            "eroina": 120000  # €120/g (60% di €200/g al dettaglio)
        },
        "price_volatility": 0.22,
        "reputation_bonuses": {
            500: {"max_kg": 3, "discount": 0.05},
            1000: {"max_kg": 4, "discount": 0.10},
            2000: {"max_kg": 6, "discount": 0.15},
            3500: {"max_kg": 10, "discount": 0.20}
        }
    },
    "colombiani_elite": {
        "name": "Elite Colombiana",
        "emoji": "🇨🇴",
        "description": "Cartello d'elite - cocaina rosa di massima purezza",
        "min_reputation": 400,
        "max_kg_per_order": 1,
        "location": "lago_zancudo",
        "specialties": ["cocaina_rosa"],
        "base_prices": {
            "cocaina_rosa": 90000  # €90/g (60% di €150/g al dettaglio)
        },
        "price_volatility": 0.25,
        "reputation_bonuses": {
            700: {"max_kg": 2, "discount": 0.05},
            1500: {"max_kg": 3, "discount": 0.10},
            2500: {"max_kg": 5, "discount": 0.15},
            4000: {"max_kg": 8, "discount": 0.20}
        }
    }
}


# ========== FUNZIONI FORNITORI ==========

def get_supplier_data():
    """Ottiene i dati dei fornitori"""
    return load_distribution_data(SUPPLIERS_FILE)


def save_supplier_data(data):
    """Salva i dati dei fornitori"""
    save_distribution_data(SUPPLIERS_FILE, data)


def get_supplier_reputation():
    """Ottiene la reputazione con i fornitori"""
    return load_distribution_data(SUPPLIER_REPUTATION_FILE)


def save_supplier_reputation(data):
    """Salva la reputazione con i fornitori"""
    save_distribution_data(SUPPLIER_REPUTATION_FILE, data)


def get_supplier_orders():
    """Ottiene gli ordini attivi"""
    return load_distribution_data(SUPPLIER_ORDERS_FILE)


def save_supplier_orders(data):
    """Salva gli ordini attivi"""
    save_distribution_data(SUPPLIER_ORDERS_FILE, data)


def calculate_supplier_price(supplier_id, item, user_reputation=0):
    """Calcola il prezzo attuale di un item da un fornitore"""
    supplier = SUPPLIERS_CONFIG[supplier_id]
    base_price = supplier["base_prices"].get(item, 10000)

    # Volatilità del prezzo (±volatility%)
    volatility = supplier["price_volatility"]
    price_variation = random.uniform(1 - volatility, 1 + volatility)
    current_price = base_price * price_variation

    # Sconto per reputazione
    discount = 0
    for rep_threshold, bonus in supplier["reputation_bonuses"].items():
        if user_reputation >= rep_threshold:
            discount = bonus.get("discount", 0)

    final_price = current_price * (1 - discount)
    return round(final_price, 2)


def get_available_suppliers(user_reputation_data):
    """Ottiene i fornitori disponibili per l'utente"""
    available = {}

    for supplier_id, supplier_config in SUPPLIERS_CONFIG.items():
        user_rep = user_reputation_data.get(supplier_id, 0)
        if user_rep >= supplier_config["min_reputation"]:
            available[supplier_id] = supplier_config

    return available


def get_max_order_kg(supplier_id, user_reputation):
    """Calcola il massimo kg ordinabile da un fornitore"""
    supplier = SUPPLIERS_CONFIG[supplier_id]
    base_max = supplier["max_kg_per_order"]

    # Bonus reputazione
    for rep_threshold, bonus in supplier["reputation_bonuses"].items():
        if user_reputation >= rep_threshold:
            base_max = bonus.get("max_kg", base_max)

    return base_max


def check_supplier_role(user, guild):
    """Controlla se l'utente ha il ruolo richiesto per i fornitori"""
    if SUPPLIER_ROLE_ID is None:
        return True  # Nessun controllo ruolo se ID non impostato

    required_role = guild.get_role(SUPPLIER_ROLE_ID)
    if not required_role:
        return True  # Se il ruolo non esiste, permetti l'accesso

    return required_role in user.roles


# ========== VIEWS SISTEMA FORNITORI ==========

class SupplierMainView(discord.ui.View):
    def __init__(self, guild, user):
        super().__init__(timeout=300)
        self.guild = guild
        self.user = user

    @discord.ui.button(label='🌍 Lista Fornitori', style=discord.ButtonStyle.primary, emoji='🌍')
    async def list_suppliers(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        # Controlla ruolo
        if not check_supplier_role(interaction.user, self.guild):
            role = self.guild.get_role(SUPPLIER_ROLE_ID)
            role_name = role.name if role else f"ID {SUPPLIER_ROLE_ID}"
            await interaction.response.send_message(
                f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori!", ephemeral=True)
            return

        reputation_data = get_supplier_reputation()
        user_rep_data = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {})
        available_suppliers = get_available_suppliers(user_rep_data)

        if not available_suppliers:
            embed = discord.Embed(
                title="❌ Nessun Fornitore Disponibile",
                description="Non hai abbastanza reputazione per accedere ai fornitori. Inizia con attività criminali per costruire la tua reputazione.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(
            title="🌍 Fornitori Disponibili",
            description="Seleziona un fornitore per vedere i dettagli e fare ordini",
            color=discord.Color.blue()
        )

        for supplier_id, supplier_config in available_suppliers.items():
            user_rep = user_rep_data.get(supplier_id, 0)
            max_kg = get_max_order_kg(supplier_id, user_rep)
            location = GTA_LOCATIONS[supplier_config["location"]]

            embed.add_field(
                name=f"{supplier_config['emoji']} {supplier_config['name']}",
                value=f"**Reputazione:** {user_rep}\n**Max ordine:** {max_kg}kg\n**Location:** {location['emoji']} {location['name']}\n**Rischio:** {location['risk_level']}",
                inline=True
            )

        view = SupplierSelectionView(list(available_suppliers.keys()), self.guild, interaction.user)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='📊 Mia Reputazione', style=discord.ButtonStyle.secondary, emoji='📊')
    async def my_reputation(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        # Controlla ruolo
        if not check_supplier_role(interaction.user, self.guild):
            role = self.guild.get_role(SUPPLIER_ROLE_ID)
            role_name = role.name if role else f"ID {SUPPLIER_ROLE_ID}"
            await interaction.response.send_message(
                f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori!", ephemeral=True)
            return

        reputation_data = get_supplier_reputation()
        user_rep_data = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {})

        embed = discord.Embed(
            title=f"📊 Reputazione di {interaction.user.display_name}",
            color=discord.Color.gold()
        )

        if not user_rep_data:
            embed.description = "Non hai ancora reputazione con nessun fornitore. Completa ordini per aumentare la tua reputazione!"
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        for supplier_id, reputation in user_rep_data.items():
            if supplier_id in SUPPLIERS_CONFIG:
                supplier = SUPPLIERS_CONFIG[supplier_id]

                # Trova il prossimo bonus
                next_bonus = None
                for threshold in sorted(supplier["reputation_bonuses"].keys()):
                    if reputation < threshold:
                        next_bonus = threshold
                        break

                bonus_text = ""
                if next_bonus:
                    needed = next_bonus - reputation
                    bonus_text = f"\n**Prossimo bonus:** {next_bonus} (-{needed} punti)"
                else:
                    bonus_text = "\n**Status:** 🌟 Massimo livello!"

                embed.add_field(
                    name=f"{supplier['emoji']} {supplier['name']}",
                    value=f"**Reputazione:** {reputation}{bonus_text}",
                    inline=True
                )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label='📦 Ordini Attivi', style=discord.ButtonStyle.gray, emoji='📦')
    async def active_orders(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("❌ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        # Controlla ruolo
        if not check_supplier_role(interaction.user, self.guild):
            role = self.guild.get_role(SUPPLIER_ROLE_ID)
            role_name = role.name if role else f"ID {SUPPLIER_ROLE_ID}"
            await interaction.response.send_message(
                f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori!", ephemeral=True)
            return

        orders_data = get_supplier_orders()
        user_orders = orders_data.get(str(self.guild.id), {}).get(str(interaction.user.id), [])

        if not user_orders:
            embed = discord.Embed(
                title="📭 Nessun Ordine Attivo",
                description="Non hai ordini in corso con i fornitori.",
                color=discord.Color(0x808080)
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(
            title="📦 I Tuoi Ordini Attivi",
            color=discord.Color.orange()
        )

        for i, order in enumerate(user_orders, 1):
            supplier = SUPPLIERS_CONFIG[order['supplier_id']]
            location = GTA_LOCATIONS[supplier['location']]

            delivery_time = datetime.fromtimestamp(order['delivery_time'])
            time_left = delivery_time - datetime.now()

            if time_left.total_seconds() > 0:
                status = f"⏰ Pronto <t:{int(order['delivery_time'])}:R>"
            else:
                status = "✅ **PRONTO PER IL RITIRO!**"

            embed.add_field(
                name=f"📦 Ordine #{i}",
                value=f"**Fornitore:** {supplier['emoji']} {supplier['name']}\n**Prodotto:** {order['quantity']}kg di {order['item']}\n**Location:** {location['emoji']} {location['name']}\n**Status:** {status}",
                inline=True
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)


class SupplierSelectionView(discord.ui.View):
    def __init__(self, supplier_ids, guild, user):
        super().__init__(timeout=180)
        self.supplier_ids = supplier_ids
        self.guild = guild
        self.user = user

        # Crea bottoni per ogni fornitore (max 5)
        for i, supplier_id in enumerate(supplier_ids[:5]):
            supplier = SUPPLIERS_CONFIG[supplier_id]
            button = discord.ui.Button(
                label=f"{supplier['emoji']} {supplier['name'][:15]}...",
                style=discord.ButtonStyle.secondary,
                custom_id=f"supplier_{i}"
            )
            button.callback = self.create_supplier_callback(supplier_id)
            self.add_item(button)

    def create_supplier_callback(self, supplier_id):
        async def supplier_callback(interaction):
            supplier = SUPPLIERS_CONFIG[supplier_id]
            location = GTA_LOCATIONS[supplier['location']]

            reputation_data = get_supplier_reputation()
            user_rep = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {}).get(supplier_id, 0)
            max_kg = get_max_order_kg(supplier_id, user_rep)

            embed = discord.Embed(
                title=f"{supplier['emoji']} {supplier['name']}",
                description=supplier['description'],
                color=discord.Color.blue()
            )

            embed.add_field(
                name="📍 Location di Ritiro",
                value=f"{location['emoji']} **{location['name']}**\n{location['description']}\n**Livello di Rischio:** {location['risk_level']}",
                inline=False
            )

            embed.add_field(
                name="📊 La Tua Reputazione",
                value=f"**Punti:** {user_rep}\n**Max ordine:** {max_kg}kg",
                inline=True
            )

            # Mostra prodotti disponibili
            products_text = ""
            for item, base_price in supplier['base_prices'].items():
                current_price = calculate_supplier_price(supplier_id, item, user_rep)
                discount = ((base_price - current_price) / base_price) * 100 if current_price < base_price else 0

                products_text += f"• **{item.replace('_', ' ').title()}**\n"
                products_text += f"  €{current_price:,.2f}/kg"
                if discount > 0:
                    products_text += f" (-{discount:.1f}%)"
                products_text += "\n\n"

            embed.add_field(
                name="💰 Prodotti Disponibili",
                value=products_text,
                inline=False
            )

            # Prossimi bonus reputazione
            next_bonuses = []
            for threshold, bonus in supplier['reputation_bonuses'].items():
                if user_rep < threshold:
                    next_bonuses.append(
                        f"**{threshold}:** Max {bonus.get('max_kg', 'N/A')}kg, -{bonus.get('discount', 0) * 100:.0f}% sconto")
                    if len(next_bonuses) >= 2:
                        break

            if next_bonuses:
                embed.add_field(
                    name="🎯 Prossimi Bonus",
                    value="\n".join(next_bonuses),
                    inline=False
                )

            view = SupplierDetailView(supplier_id, self.guild, interaction.user)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        return supplier_callback


class SupplierDetailView(discord.ui.View):
    def __init__(self, supplier_id, guild, user):
        super().__init__(timeout=300)
        self.supplier_id = supplier_id
        self.guild = guild
        self.user = user

    @discord.ui.button(label='🛒 Fai Ordine', style=discord.ButtonStyle.green, emoji='🛒')
    async def make_order(self, interaction: discord.Interaction, button: discord.ui.Button):
        supplier = SUPPLIERS_CONFIG[self.supplier_id]
        products = list(supplier['base_prices'].keys())

        view = ProductSelectionView(self.supplier_id, products, self.guild, interaction.user)

        embed = discord.Embed(
            title=f"🛒 Seleziona Prodotto - {supplier['name']}",
            description="Scegli il prodotto che vuoi ordinare:",
            color=discord.Color.green()
        )

        reputation_data = get_supplier_reputation()
        user_rep = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {}).get(self.supplier_id,
                                                                                                     0)

        for product in products:
            current_price = calculate_supplier_price(self.supplier_id, product, user_rep)
            embed.add_field(
                name=f"💊 {product.replace('_', ' ').title()}",
                value=f"€{current_price:,.2f}/kg",
                inline=True
            )

        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='📍 Info Location', style=discord.ButtonStyle.gray, emoji='📍')
    async def location_info(self, interaction: discord.Interaction, button: discord.ui.Button):
        supplier = SUPPLIERS_CONFIG[self.supplier_id]
        location = GTA_LOCATIONS[supplier['location']]

        embed = discord.Embed(
            title=f"📍 {location['name']}",
            description=location['description'],
            color=discord.Color.purple()
        )

        embed.add_field(
            name="⚠️ Livello di Rischio",
            value=location['risk_level'],
            inline=True
        )

        embed.add_field(
            name="🚗 Come Arrivarci",
            value="Usa il GPS del tuo veicolo per raggiungere la location indicata. Fai attenzione alle pattuglie della polizia!",
            inline=False
        )

        # Info aggiuntive basate sul rischio
        risk_info = {
            "Molto Basso": "🟢 Area sicura, poche pattuglie",
            "Basso": "🟡 Occasionali controlli di polizia",
            "Medio": "🟠 Presenza moderata delle forze dell'ordine",
            "Alto": "🔴 Area sorvegliata, alto rischio",
            "Molto Alto": "🚨 Zona ad alto rischio, massima attenzione"
        }

        embed.add_field(
            name="ℹ️ Informazioni Aggiuntive",
            value=risk_info.get(location['risk_level'], "Informazioni non disponibili"),
            inline=False
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)


class ProductSelectionView(discord.ui.View):
    def __init__(self, supplier_id, products, guild, user):
        super().__init__(timeout=180)
        self.supplier_id = supplier_id
        self.products = products
        self.guild = guild
        self.user = user

        # Crea bottoni per ogni prodotto
        for i, product in enumerate(products[:5]):
            button = discord.ui.Button(
                label=f"💊 {product.replace('_', ' ').title()}",
                style=discord.ButtonStyle.secondary,
                custom_id=f"product_{i}"
            )
            button.callback = self.create_product_callback(product)
            self.add_item(button)

    def create_product_callback(self, product):
        async def product_callback(interaction):
            modal = OrderQuantityModal(self.supplier_id, product, self.guild)
            await interaction.response.send_modal(modal)

        return product_callback


class OrderQuantityModal(discord.ui.Modal):
    def __init__(self, supplier_id, product, guild):
        super().__init__(title=f"Ordina {product.replace('_', ' ').title()}")
        self.supplier_id = supplier_id
        self.product = product
        self.guild = guild

    quantity = discord.ui.TextInput(
        label='Quantità (kg)',
        placeholder='Inserisci la quantità in chilogrammi...',
        min_length=1,
        max_length=10,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        try:
            kg_amount = float(self.quantity.value)
            if kg_amount <= 0:
                raise ValueError("Quantità deve essere positiva")
        except ValueError:
            await interaction.response.send_message("❌ Inserisci una quantità valida!", ephemeral=True)
            return

        supplier = SUPPLIERS_CONFIG[self.supplier_id]
        reputation_data = get_supplier_reputation()
        user_rep = reputation_data.get(str(self.guild.id), {}).get(str(interaction.user.id), {}).get(self.supplier_id,
                                                                                                     0)
        max_kg = get_max_order_kg(self.supplier_id, user_rep)

        if kg_amount > max_kg:
            await interaction.response.send_message(
                f"❌ Puoi ordinare massimo {max_kg}kg da questo fornitore! Aumenta la tua reputazione per ordini più grandi.",
                ephemeral=True)
            return

        # Calcola prezzo e tempo di consegna
        unit_price = calculate_supplier_price(self.supplier_id, self.product, user_rep)
        total_price = unit_price * kg_amount

        # Tempo di consegna: 30-90 minuti
        delivery_minutes = random.randint(30, 90)
        delivery_time = time.time() + (delivery_minutes * 60)

        embed = discord.Embed(
            title="🛒 Conferma Ordine",
            description=f"Confermi questo ordine da **{supplier['name']}**?",
            color=discord.Color.orange()
        )

        embed.add_field(name="💊 Prodotto", value=f"{kg_amount}kg di {self.product.replace('_', ' ').title()}",
                        inline=True)
        embed.add_field(name="💰 Prezzo Totale", value=f"€{total_price:,.2f}", inline=True)
        embed.add_field(name="📍 Ritiro",
                        value=f"{GTA_LOCATIONS[supplier['location']]['emoji']} {GTA_LOCATIONS[supplier['location']]['name']}",
                        inline=True)
        embed.add_field(name="⏰ Tempo Consegna", value=f"~{delivery_minutes} minuti", inline=True)
        embed.add_field(name="💵 Prezzo/kg", value=f"€{unit_price:,.2f}", inline=True)
        embed.add_field(name="📊 Reputazione Guadagnata", value=f"+{int(kg_amount * 10)} punti", inline=True)

        view = OrderConfirmView(self.supplier_id, self.product, kg_amount, total_price, delivery_time, self.guild)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


class OrderConfirmView(discord.ui.View):
    def __init__(self, supplier_id, product, quantity, total_price, delivery_time, guild):
        super().__init__(timeout=60)
        self.supplier_id = supplier_id
        self.product = product
        self.quantity = quantity
        self.total_price = total_price
        self.delivery_time = delivery_time
        self.guild = guild

    @discord.ui.button(label='✅ Conferma Ordine', style=discord.ButtonStyle.green, emoji='✅')
    async def confirm_order(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Simula successo ordine (95% di successo)
        success = random.randint(1, 100) <= 95

        if success:
            # Salva l'ordine
            orders_data = get_supplier_orders()
            guild_orders = orders_data.get(str(self.guild.id), {})
            user_orders = guild_orders.get(str(interaction.user.id), [])

            new_order = {
                'supplier_id': self.supplier_id,
                'item': self.product,
                'quantity': self.quantity,
                'total_price': self.total_price,
                'delivery_time': self.delivery_time,
                'order_time': time.time(),
                'status': 'in_transit'
            }

            user_orders.append(new_order)
            guild_orders[str(interaction.user.id)] = user_orders
            orders_data[str(self.guild.id)] = guild_orders
            save_supplier_orders(orders_data)

            # Aumenta reputazione
            reputation_data = get_supplier_reputation()
            guild_rep = reputation_data.get(str(self.guild.id), {})
            user_rep = guild_rep.get(str(interaction.user.id), {})

            rep_gain = int(self.quantity * 10)  # 10 punti per kg
            user_rep[self.supplier_id] = user_rep.get(self.supplier_id, 0) + rep_gain

            guild_rep[str(interaction.user.id)] = user_rep
            reputation_data[str(self.guild.id)] = guild_rep
            save_supplier_reputation(reputation_data)

            supplier = SUPPLIERS_CONFIG[self.supplier_id]
            location = GTA_LOCATIONS[supplier['location']]

            embed = discord.Embed(
                title="✅ Ordine Confermato!",
                description=f"Il tuo ordine da **{supplier['name']}** è stato piazzato con successo!",
                color=discord.Color.green()
            )

            embed.add_field(name="📦 Dettagli", value=f"{self.quantity}kg di {self.product.replace('_', ' ').title()}",
                            inline=True)
            embed.add_field(name="📍 Ritiro", value=f"{location['emoji']} {location['name']}", inline=True)
            embed.add_field(name="⏰ Pronto", value=f"<t:{int(self.delivery_time)}:R>", inline=True)
            embed.add_field(name="🎯 Reputazione", value=f"+{rep_gain} punti con {supplier['name']}", inline=False)
            embed.add_field(name="💡 Prossimo Passo",
                            value="Recati alla location quando l'ordine sarà pronto per il ritiro!", inline=False)

        else:
            # Ordine fallito
            reasons = [
                "Il fornitore ha avuto problemi con le autorità",
                "La spedizione è stata intercettata",
                "Problemi logistici imprevisti",
                "Il fornitore è temporaneamente non disponibile",
                "Interferenze nelle comunicazioni"
            ]
            reason = random.choice(reasons)

            embed = discord.Embed(
                title="❌ Ordine Fallito!",
                description=f"Il tuo ordine da **{SUPPLIERS_CONFIG[self.supplier_id]['name']}** è fallito!",
                color=discord.Color.red()
            )
            embed.add_field(name="🚫 Motivo", value=reason, inline=False)
            embed.add_field(name="💡 Suggerimento", value="Riprova più tardi o contatta un altro fornitore",
                            inline=False)

        # Disabilita bottoni
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label='❌ Annulla', style=discord.ButtonStyle.red, emoji='❌')
    async def cancel_order(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="❌ Ordine Annullato",
            description="Hai annullato l'ordine.",
            color=discord.Color(0x808080)
        )

        # Disabilita bottoni
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)


# ========== COMANDI FORNITORI ==========

@bot.command(name='fornitori')
async def suppliers_menu(ctx):
    """Menu principale dei fornitori"""

    # Controlla ruolo se configurato
    if not check_supplier_role(ctx.author, ctx.guild):
        role = ctx.guild.get_role(SUPPLIER_ROLE_ID)
        role_name = role.name if role else f"ID {SUPPLIER_ROLE_ID}"

        embed = discord.Embed(
            title="❌ Accesso Negato",
            description=f"Hai bisogno del ruolo **{role_name}** per accedere al sistema fornitori!",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title="🌍 Sistema Fornitori Internazionali",
        description="Accesso al network globale di fornitori di sostanze illegali",
        color=discord.Color.blue()
    )

    embed.add_field(
        name="📋 Come Funziona",
        value="1️⃣ Costruisci reputazione con i fornitori\n2️⃣ Sblocca prodotti e quantità maggiori\n3️⃣ Ritira gli ordini nelle location di GTA 5\n4️⃣ Ottieni sconti con la reputazione alta",
        inline=False
    )

    embed.add_field(
        name="🎯 Sistema Reputazione",
        value="• Guadagni **10 punti** per ogni kg ordinato\n• La reputazione sblocca bonus esclusivi\n• Ogni fornitore ha la sua reputazione separata",
        inline=False
    )

    embed.add_field(
        name="📍 Location GTA 5",
        value="Gli ordini vanno ritirati in location specifiche di Los Santos. Alcune sono più rischiose di altre!",
        inline=False
    )

    view = SupplierMainView(ctx.guild, ctx.author)
    await ctx.send(embed=embed, view=view)


@bot.command(name='ritira_ordine')
async def pickup_order(ctx, order_number: int = None):
    """Ritira un ordine completato"""

    # Controlla ruolo se configurato
    if not check_supplier_role(ctx.author, ctx.guild):
        role = ctx.guild.get_role(SUPPLIER_ROLE_ID)
        role_name = role.name if role else f"ID {SUPPLIER_ROLE_ID}"
        await ctx.send(f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori!")
        return

    orders_data = get_supplier_orders()
    user_orders = orders_data.get(str(ctx.guild.id), {}).get(str(ctx.author.id), [])

    if not user_orders:
        await ctx.send("❌ Non hai ordini da ritirare!")
        return

    if order_number is None:
        # Mostra lista ordini pronti
        ready_orders = []
        for i, order in enumerate(user_orders, 1):
            if order['delivery_time'] <= time.time():
                ready_orders.append((i, order))

        if not ready_orders:
            embed = discord.Embed(
                title="⏰ Nessun Ordine Pronto",
                description="Tutti i tuoi ordini sono ancora in transito.",
                color=discord.Color.orange()
            )

            for i, order in enumerate(user_orders, 1):
                supplier = SUPPLIERS_CONFIG[order['supplier_id']]
                time_left = order['delivery_time'] - time.time()
                if time_left > 0:
                    embed.add_field(
                        name=f"📦 Ordine #{i}",
                        value=f"**Fornitore:** {supplier['emoji']} {supplier['name']}\n**Prodotto:** {order['quantity']}kg di {order['item']}\n**Pronto:** <t:{int(order['delivery_time'])}:R>",
                        inline=True
                    )

            await ctx.send(embed=embed)
            return

        embed = discord.Embed(
            title="📦 Ordini Pronti per il Ritiro",
            description="Usa `!ritira_ordine <numero>` per ritirare un ordine specifico",
            color=discord.Color.green()
        )

        for order_num, order in ready_orders:
            supplier = SUPPLIERS_CONFIG[order['supplier_id']]
            location = GTA_LOCATIONS[supplier['location']]

            embed.add_field(
                name=f"📦 Ordine #{order_num} - PRONTO!",
                value=f"**Fornitore:** {supplier['emoji']} {supplier['name']}\n**Prodotto:** {order['quantity']}kg di {order['item']}\n**Location:** {location['emoji']} {location['name']}\n**Valore:** €{order['total_price']:,.2f}",
                inline=True
            )

        await ctx.send(embed=embed)
        return

    # Ritira ordine specifico
    if order_number < 1 or order_number > len(user_orders):
        await ctx.send(f"❌ Ordine #{order_number} non trovato! Hai {len(user_orders)} ordini totali.")
        return

    order = user_orders[order_number - 1]

    if order['delivery_time'] > time.time():
        time_left = order['delivery_time'] - time.time()
        minutes_left = int(time_left / 60)
        await ctx.send(f"❌ L'ordine #{order_number} non è ancora pronto! Tempo rimanente: {minutes_left} minuti.")
        return

    # Simula ritiro (90% successo)
    success = random.randint(1, 100) <= 90

    supplier = SUPPLIERS_CONFIG[order['supplier_id']]
    location = GTA_LOCATIONS[supplier['location']]

    if success:
        # Ritiro riuscito
        embed = discord.Embed(
            title="✅ Ritiro Completato!",
            description=f"Hai ritirato con successo il tuo ordine da **{supplier['name']}**!",
            color=discord.Color.green()
        )

        embed.add_field(name="📦 Prodotto Ritirato",
                        value=f"{order['quantity']}kg di {order['item'].replace('_', ' ').title()}", inline=True)
        embed.add_field(name="📍 Location", value=f"{location['emoji']} {location['name']}", inline=True)
        embed.add_field(name="💰 Valore", value=f"€{order['total_price']:,.2f}", inline=True)
        embed.add_field(name="🎯 Status", value="✅ Prodotto aggiunto al tuo inventario", inline=False)

        # Rimuovi ordine dalla lista
        user_orders.pop(order_number - 1)

    else:
        # Ritiro fallito
        risks = [
            "Controllo di polizia nella zona",
            "Il fornitore non si è presentato",
            "Area sotto sorveglianza",
            "Problemi di sicurezza imprevisti",
            "Interferenze esterne"
        ]
        risk = random.choice(risks)

        embed = discord.Embed(
            title="❌ Ritiro Fallito!",
            description=f"Non sei riuscito a ritirare l'ordine da **{supplier['name']}**!",
            color=discord.Color.red()
        )

        embed.add_field(name="🚫 Motivo", value=risk, inline=False)
        embed.add_field(name="📍 Location", value=f"{location['emoji']} {location['name']}", inline=True)
        embed.add_field(name="⚠️ Conseguenze", value="L'ordine è stato perso. Fai più attenzione la prossima volta!",
                        inline=False)

        # Rimuovi ordine anche se fallito
        user_orders.pop(order_number - 1)

    # Salva modifiche
    orders_data[str(ctx.guild.id)][str(ctx.author.id)] = user_orders
    save_supplier_orders(orders_data)

    await ctx.send(embed=embed)


@bot.command(name='reputazione_fornitori', aliases=['rep_fornitori'])
async def supplier_reputation_command(ctx, member: discord.Member = None):
    """Mostra la reputazione con i fornitori"""

    # Controlla ruolo se configurato
    if not check_supplier_role(ctx.author, ctx.guild):
        role = ctx.guild.get_role(SUPPLIER_ROLE_ID)
        role_name = role.name if role else f"ID {SUPPLIER_ROLE_ID}"
        await ctx.send(f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori!")
        return

    target_user = member or ctx.author

    # Solo admin possono vedere reputazione altrui
    if member and not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Solo gli amministratori possono vedere la reputazione di altri utenti!")
        return

    reputation_data = get_supplier_reputation()
    user_rep_data = reputation_data.get(str(ctx.guild.id), {}).get(str(target_user.id), {})

    embed = discord.Embed(
        title=f"📊 Reputazione Fornitori - {target_user.display_name}",
        color=discord.Color.gold()
    )

    if not user_rep_data:
        embed.description = "Nessuna reputazione con i fornitori ancora stabilita."
        await ctx.send(embed=embed)
        return

    total_reputation = sum(user_rep_data.values())
    embed.description = f"**Reputazione Totale:** {total_reputation} punti"

    for supplier_id, reputation in user_rep_data.items():
        if supplier_id in SUPPLIERS_CONFIG:
            supplier = SUPPLIERS_CONFIG[supplier_id]

            # Trova livello attuale
            current_level = 0
            next_bonus = None
            current_bonus = None

            for threshold in sorted(supplier["reputation_bonuses"].keys()):
                if reputation >= threshold:
                    current_level = threshold
                    current_bonus = supplier["reputation_bonuses"][threshold]
                else:
                    next_bonus = threshold
                    break

            level_text = f"**Punti:** {reputation}"
            if current_bonus:
                level_text += f"\n**Livello:** {current_level}"
                level_text += f"\n**Max ordine:** {current_bonus.get('max_kg', 'N/A')}kg"
                level_text += f"\n**Sconto:** {current_bonus.get('discount', 0) * 100:.0f}%"

            if next_bonus:
                needed = next_bonus - reputation
                level_text += f"\n**Prossimo:** {next_bonus} (-{needed})"
            else:
                level_text += f"\n🌟 **Livello Massimo!**"

            embed.add_field(
                name=f"{supplier['emoji']} {supplier['name']}",
                value=level_text,
                inline=True
            )

    await ctx.send(embed=embed)


@bot.command(name='location_fornitori')
async def supplier_locations(ctx):
    """Mostra tutte le location dei fornitori"""

    # Controlla ruolo se configurato
    if not check_supplier_role(ctx.author, ctx.guild):
        role = ctx.guild.get_role(SUPPLIER_ROLE_ID)
        role_name = role.name if role else f"ID {SUPPLIER_ROLE_ID}"
        await ctx.send(f"❌ Hai bisogno del ruolo **{role_name}** per accedere ai fornitori!")
        return

    embed = discord.Embed(
        title="📍 Location Fornitori - GTA 5",
        description="Tutte le location dove puoi ritirare gli ordini dai fornitori",
        color=discord.Color.purple()
    )

    # Raggruppa fornitori per location
    location_suppliers = {}
    for supplier_id, supplier_config in SUPPLIERS_CONFIG.items():
        location_key = supplier_config['location']
        if location_key not in location_suppliers:
            location_suppliers[location_key] = []
        location_suppliers[location_key].append(supplier_config)

    for location_key, suppliers in location_suppliers.items():
        location = GTA_LOCATIONS[location_key]

        suppliers_text = ""
        for supplier in suppliers:
            suppliers_text += f"• {supplier['emoji']} {supplier['name']}\n"

        embed.add_field(
            name=f"{location['emoji']} {location['name']}",
            value=f"**Descrizione:** {location['description']}\n**Rischio:** {location['risk_level']}\n\n**Fornitori:**\n{suppliers_text}",
            inline=True
        )

    embed.set_footer(text="Fai attenzione al livello di rischio quando ritiri gli ordini!")
    await ctx.send(embed=embed)


# ========== COMANDI ADMIN FORNITORI ==========

@bot.command(name='set_supplier_role')
@commands.has_permissions(administrator=True)
async def set_supplier_role(ctx, role: discord.Role = None):
    """Imposta il ruolo richiesto per accedere ai fornitori (admin)"""
    global SUPPLIER_ROLE_ID

    if role is None:
        SUPPLIER_ROLE_ID = None
        embed = discord.Embed(
            title="✅ Ruolo Fornitori Rimosso",
            description="Il controllo del ruolo per i fornitori è stato disabilitato. Tutti possono accedere.",
            color=discord.Color.green()
        )
    else:
        SUPPLIER_ROLE_ID = role.id
        embed = discord.Embed(
            title="✅ Ruolo Fornitori Impostato",
            description=f"Solo gli utenti con il ruolo {role.mention} possono accedere ai fornitori.",
            color=discord.Color.green()
        )
        embed.add_field(name="🆔 ID Ruolo", value=f"`{role.id}`", inline=False)

    await ctx.send(embed=embed)


@bot.command(name='add_reputation')
@commands.has_permissions(administrator=True)
async def add_reputation(ctx, member: discord.Member, supplier_name: str, amount: int):
    """Aggiungi reputazione manualmente (admin)"""

    # Trova fornitore
    supplier_id = None
    for sid, config in SUPPLIERS_CONFIG.items():
        if supplier_name.lower() in config['name'].lower():
            supplier_id = sid
            break

    if not supplier_id:
        available_suppliers = [config['name'] for config in SUPPLIERS_CONFIG.values()]
        await ctx.send(
            f"❌ Fornitore '{supplier_name}' non trovato!\n**Fornitori disponibili:** {', '.join(available_suppliers)}")
        return

    reputation_data = get_supplier_reputation()
    guild_rep = reputation_data.get(str(ctx.guild.id), {})
    user_rep = guild_rep.get(str(member.id), {})

    old_rep = user_rep.get(supplier_id, 0)
    new_rep = max(0, old_rep + amount)
    user_rep[supplier_id] = new_rep

    guild_rep[str(member.id)] = user_rep
    reputation_data[str(ctx.guild.id)] = guild_rep
    save_supplier_reputation(reputation_data)

    supplier = SUPPLIERS_CONFIG[supplier_id]

    embed = discord.Embed(
        title="✅ Reputazione Modificata",
        description=f"Reputazione di {member.mention} con **{supplier['name']}** modificata!",
        color=discord.Color.green()
    )

    embed.add_field(name="👤 Utente", value=member.display_name, inline=True)
    embed.add_field(name="🏢 Fornitore", value=f"{supplier['emoji']} {supplier['name']}", inline=True)
    embed.add_field(name="📊 Cambiamento", value=f"{old_rep} → {new_rep} ({amount:+})", inline=True)

    await ctx.send(embed=embed)


@bot.command(name='clear_orders')
@commands.has_permissions(administrator=True)
async def clear_orders(ctx, member: discord.Member = None):
    """Cancella tutti gli ordini di un utente (admin)"""

    orders_data = get_supplier_orders()
    guild_orders = orders_data.get(str(ctx.guild.id), {})

    if member:
        # Cancella ordini di un utente specifico
        if str(member.id) in guild_orders:
            del guild_orders[str(member.id)]
            orders_data[str(ctx.guild.id)] = guild_orders
            save_supplier_orders(orders_data)

            await ctx.send(f"✅ Tutti gli ordini di {member.mention} sono stati cancellati!")
        else:
            await ctx.send(f"❌ {member.mention} non ha ordini attivi!")
    else:
        # Cancella tutti gli ordini del server
        orders_data[str(ctx.guild.id)] = {}
        save_supplier_orders(orders_data)

        await ctx.send("✅ Tutti gli ordini del server sono stati cancellati!")


@bot.command(name='supplier_stats')
@commands.has_permissions(administrator=True)
async def supplier_stats(ctx):
    """Statistiche complete del sistema fornitori (admin)"""

    reputation_data = get_supplier_reputation()
    orders_data = get_supplier_orders()

    guild_rep = reputation_data.get(str(ctx.guild.id), {})
    guild_orders = orders_data.get(str(ctx.guild.id), {})

    embed = discord.Embed(
        title="📊 Statistiche Sistema Fornitori",
        description="Panoramica completa dell'attività",
        color=discord.Color.blue()
    )

    # Statistiche generali
    total_users = len(guild_rep)
    total_orders = sum(len(orders) for orders in guild_orders.values())

    embed.add_field(name="👥 Utenti Attivi", value=total_users, inline=True)
    embed.add_field(name="📦 Ordini Totali", value=total_orders, inline=True)
    embed.add_field(name="🏢 Fornitori", value=len(SUPPLIERS_CONFIG), inline=True)

    # Top utenti per reputazione
    top_users = []
    for user_id, user_rep in guild_rep.items():
        total_rep = sum(user_rep.values())
        member = ctx.guild.get_member(int(user_id))
        if member and total_rep > 0:
            top_users.append((member.display_name, total_rep))

    top_users.sort(key=lambda x: x[1], reverse=True)

    if top_users:
        top_text = ""
        for i, (name, rep) in enumerate(top_users[:5], 1):
            top_text += f"{i}. **{name}** - {rep} punti\n"

        embed.add_field(name="🏆 Top Reputazione", value=top_text, inline=False)

    # Statistiche per fornitore
    supplier_stats = {}
    for user_rep in guild_rep.values():
        for supplier_id, rep in user_rep.items():
            if supplier_id not in supplier_stats:
                supplier_stats[supplier_id] = {'total_rep': 0, 'users': 0}
            supplier_stats[supplier_id]['total_rep'] += rep
            supplier_stats[supplier_id]['users'] += 1

    if supplier_stats:
        stats_text = ""
        for supplier_id, stats in supplier_stats.items():
            if supplier_id in SUPPLIERS_CONFIG:
                supplier = SUPPLIERS_CONFIG[supplier_id]
                avg_rep = stats['total_rep'] / stats['users']
                stats_text += f"{supplier['emoji']} **{supplier['name']}**\n"
                stats_text += f"  Utenti: {stats['users']} | Media rep: {avg_rep:.1f}\n\n"

        embed.add_field(name="📈 Statistiche Fornitori", value=stats_text, inline=False)

    await ctx.send(embed=embed)


# ========== HELP FORNITORI ==========

@bot.command(name='help_fornitori')
async def help_suppliers(ctx):
    """Guida completa al sistema fornitori"""
    embed = discord.Embed(
        title="🌍 Guida Sistema Fornitori",
        description="Guida completa al network internazionale di fornitori",
        color=discord.Color.purple()
    )

    embed.add_field(
        name="👤 Comandi Utente",
        value="• `!fornitori` - Menu principale\n• `!ritira_ordine [numero]` - Ritira ordini\n• `!reputazione_fornitori` - La tua reputazione\n• `!location_fornitori` - Location GTA 5",
        inline=False
    )

    embed.add_field(
        name="👑 Comandi Admin",
        value="• `!set_supplier_role @ruolo` - Imposta ruolo richiesto\n• `!add_reputation @user fornitore punti` - Modifica reputazione\n• `!clear_orders [@user]` - Cancella ordini\n• `!supplier_stats` - Statistiche complete",
        inline=False
    )

    embed.add_field(
        name="🎯 Sistema Reputazione",
        value="• **10 punti** per ogni kg ordinato\n• Sblocca bonus esclusivi\n• Sconti fino al 20%\n• Ordini fino a 40kg (max livello)\n• Accesso a sostanze esclusive",
        inline=False
    )

    embed.add_field(
        name="📍 Location & Rischi",
        value="• **Molto Basso/Basso:** Sicure, consigliato per principianti\n• **Medio:** Rischio moderato\n• **Alto/Molto Alto:** Pericolose ma spesso usate dai fornitori premium",
        inline=False
    )

    embed.add_field(
        name="💡 Consigli",
        value="• Inizia con fornitori a basso rischio\n• Costruisci reputazione gradualmente\n• Ordini più grandi = più reputazione\n• Ogni fornitore ha specializzazioni diverse\n• Le location ad alto rischio hanno fornitori migliori",
        inline=False
    )

    embed.add_field(
        name="🏢 Fornitori - Progressione Sostanze del Mercato",
        value="• **🏠 Dealer Locale** - Marijuana/Hashish (0 rep) €6.7-9/g\n• **🇲🇦 Marocchini** - Hashish Premium (50 rep) €6.7-8.4/g\n• **🇲🇽 El Cartel** - Cocaina/Crack (100 rep) €15-48/g\n• **🇷🇺 Bratva** - Metanfetamina (150 rep) €72/g\n• **🇳🇱 Olandesi** - MDMA (200 rep) €27/g\n• **🇭🇰 Triadi** - Eroina (300 rep) €120/g\n• **🇨🇴 Elite** - Cocaina Rosa (400 rep) €90/g",
        inline=False
    )

    embed.add_field(
        name="💰 Margini di Profitto",
        value="**Tutti i prezzi sono il 60% del prezzo al dettaglio:**\n• Compri a €60/kg → Vendi a €100/kg = €40/kg profitto\n• Più alta la reputazione = maggiori sconti (fino al 20%)\n• Sostanze rare = margini più alti ma più rischiose",
        inline=False
    )

    await ctx.send(embed=embed)


# ========== TASK AUTOMATICI FORNITORI ==========

@tasks.loop(minutes=30)
async def check_supplier_orders():
    """Controlla ordini completati dai fornitori"""
    try:
        orders_data = get_supplier_orders()
        current_time = time.time()

        for guild_id, guild_orders in orders_data.items():
            guild = bot.get_guild(int(guild_id))
            if not guild:
                continue

            for user_id, user_orders in guild_orders.items():
                user = guild.get_member(int(user_id))
                if not user:
                    continue

                for order in user_orders:
                    # Controlla se l'ordine è appena diventato pronto
                    if (order.get('status') == 'in_transit' and
                            order['delivery_time'] <= current_time):

                        # Marca come pronto
                        order['status'] = 'ready'

                        # Invia notifica all'utente
                        try:
                            supplier = SUPPLIERS_CONFIG[order['supplier_id']]
                            location = GTA_LOCATIONS[supplier['location']]

                            embed = discord.Embed(
                                title="📦 Ordine Pronto!",
                                description=f"{user.mention}, il tuo ordine da **{supplier['name']}** è pronto per il ritiro!",
                                color=discord.Color.green()
                            )

                            embed.add_field(
                                name="📍 Location di Ritiro",
                                value=f"{location['emoji']} **{location['name']}**\n{location['description']}",
                                inline=False
                            )

                            embed.add_field(
                                name="📦 Dettagli Ordine",
                                value=f"**Prodotto:** {order['quantity']}kg di {order['item'].replace('_', ' ').title()}\n**Valore:** €{order['total_price']:,.2f}",
                                inline=True
                            )

                            embed.add_field(
                                name="⚠️ Rischio Location",
                                value=f"**Livello:** {location['risk_level']}\nFai attenzione durante il ritiro!",
                                inline=True
                            )

                            embed.add_field(
                                name="💡 Come Ritirare",
                                value="Usa `!ritira_ordine` per vedere tutti gli ordini pronti o `!ritira_ordine <numero>` per ritirare questo specifico ordine.",
                                inline=False
                            )

                            # Prova a inviare in DM, se fallisce prova in un canale generale
                            try:
                                await user.send(embed=embed)
                            except:
                                # Se DM fallisce, prova a trovare un canale generale
                                general_channel = discord.utils.get(guild.text_channels, name='generale') or \
                                                  discord.utils.get(guild.text_channels, name='general') or \
                                                  discord.utils.get(guild.text_channels, name='chat') or \
                                                  guild.text_channels[0] if guild.text_channels else None

                                if general_channel:
                                    await general_channel.send(embed=embed)

                        except Exception as e:
                            print(f"Errore nell'invio notifica ordine: {e}")

        # Salva modifiche
        save_supplier_orders(orders_data)

    except Exception as e:
        print(f"Errore nel controllo ordini fornitori: {e}")


# ========== GESTIONE ERRORI FORNITORI ==========

@set_supplier_role.error
@add_reputation.error
@clear_orders.error
@supplier_stats.error
async def supplier_admin_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Permessi Insufficienti",
            description="Solo gli amministratori possono usare questo comando!",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)


# ========== INIZIALIZZAZIONE SISTEMA FORNITORI ==========

def initialize_supplier_system():
    """Inizializza il sistema fornitori"""
    # Crea file base se non esistono
    if not os.path.exists(SUPPLIERS_FILE):
        save_distribution_data(SUPPLIERS_FILE, {})

    if not os.path.exists(SUPPLIER_REPUTATION_FILE):
        save_distribution_data(SUPPLIER_REPUTATION_FILE, {})

    if not os.path.exists(SUPPLIER_ORDERS_FILE):
        save_distribution_data(SUPPLIER_ORDERS_FILE, {})

    print("✅ Sistema fornitori inizializzato!")
    print(f"🔐 Controllo ruolo: {'Attivo' if SUPPLIER_ROLE_ID else 'Disattivato'}")
    if SUPPLIER_ROLE_ID:
        print(f"   ID Ruolo richiesto: {SUPPLIER_ROLE_ID}")


# ========== AGGIORNAMENTO HELP COMPLETO ==========

# Aggiorna il comando help_completo esistente per includere i fornitori
@bot.command(name='help_fornitori_integrazione')
async def help_suppliers_integration(ctx):
    """Informazioni sull'integrazione del sistema fornitori"""
    embed = discord.Embed(
        title="🔗 Integrazione Sistema Fornitori",
        description="Come il sistema fornitori si integra con i sistemi esistenti",
        color=discord.Color.cyan()
    )

    embed.add_field(
        name="🧪 Integrazione Laboratori",
        value="• I materiali acquistati dai fornitori possono essere usati nei laboratori\n• Sostanze pure dal sistema fornitori = input di qualità per il crafting\n• Maggiore varietà di prodotti finali",
        inline=False
    )

    embed.add_field(
        name="💊 Integrazione Distribuzione",
        value="• Prodotti di alta qualità dai fornitori = prezzi migliori sul mercato\n• Sostanze esclusive accessibili solo tramite fornitori\n• Maggiore varietà per le piazze di spaccio",
        inline=False
    )

    embed.add_field(
        name="🎯 Controllo Accessi",
        value="• Sistema di ruoli per limitare l'accesso\n• Reputazione come barriera d'ingresso\n• Progressione graduale dei contenuti",
        inline=False
    )

    embed.add_field(
        name="📊 Economia Bilanciata",
        value="• Prezzi alti ma prodotti di qualità\n• Sistema di reputazione che premia la fedeltà\n• Rischi e ricompense bilanciate",
        inline=False
    )

    embed.add_field(
        name="🚀 Installazione",
        value="Per installare il sistema fornitori:\n1️⃣ Copia il codice nel tuo file main.py\n2️⃣ Imposta SUPPLIER_ROLE_ID se vuoi limitare l'accesso\n3️⃣ Riavvia il bot\n4️⃣ Usa `!fornitori` per testare",
        inline=False
    )

    await ctx.send(embed=embed)


# ========== COMANDI DI TESTING ==========

@bot.command(name='test_fornitori')
@commands.has_permissions(administrator=True)
async def test_suppliers(ctx):
    """Testa il funzionamento del sistema fornitori (admin)"""

    embed = discord.Embed(
        title="🧪 Test Sistema Fornitori",
        description="Verifica dello stato del sistema",
        color=discord.Color.blue()
    )

    # Test file
    files_status = []
    test_files = [SUPPLIERS_FILE, SUPPLIER_REPUTATION_FILE, SUPPLIER_ORDERS_FILE]
    file_names = ["Dati Fornitori", "Reputazione", "Ordini"]

    for i, file_path in enumerate(test_files):
        status = "✅" if os.path.exists(file_path) else "❌"
        files_status.append(f"{status} {file_names[i]}")

    embed.add_field(
        name="📁 File Sistema",
        value="\n".join(files_status),
        inline=True
    )

    # Test configurazione
    config_status = []
    config_status.append(f"✅ Fornitori configurati: {len(SUPPLIERS_CONFIG)}")
    config_status.append(f"✅ Location GTA 5: {len(GTA_LOCATIONS)}")
    config_status.append(
        f"{'✅' if SUPPLIER_ROLE_ID else '⚠️'} Controllo ruolo: {'Attivo' if SUPPLIER_ROLE_ID else 'Disattivato'}")

    embed.add_field(
        name="⚙️ Configurazione",
        value="\n".join(config_status),
        inline=True
    )

    # Test comandi
    supplier_commands = ['fornitori', 'ritira_ordine', 'reputazione_fornitori', 'location_fornitori']
    loaded_commands = [cmd.name for cmd in bot.commands]

    commands_status = []
    for cmd in supplier_commands:
        status = "✅" if cmd in loaded_commands else "❌"
        commands_status.append(f"{status} !{cmd}")

    embed.add_field(
        name="🎮 Comandi",
        value="\n".join(commands_status),
        inline=True
    )

    # Test task
    task_status = "✅ Attivo" if check_supplier_orders.is_running() else "❌ Non attivo"

    embed.add_field(
        name="⏰ Task Automatici",
        value=f"📦 Controllo ordini: {task_status}",
        inline=False
    )

    # Statistiche rapide
    reputation_data = get_supplier_reputation()
    orders_data = get_supplier_orders()

    guild_rep = reputation_data.get(str(ctx.guild.id), {})
    guild_orders = orders_data.get(str(ctx.guild.id), {})

    total_users = len(guild_rep)
    total_orders = sum(len(orders) for orders in guild_orders.values())

    embed.add_field(
        name="📊 Statistiche Rapide",
        value=f"👥 Utenti con reputazione: {total_users}\n📦 Ordini attivi: {total_orders}",
        inline=False
    )

    await ctx.send(embed=embed)


# ========== AGGIORNAMENTO ON_READY ==========

# Modifica la funzione on_ready esistente per includere il task dei fornitori
@bot.event
async def on_ready():
    print(f'{bot.user} è online!')
    check_crafting.start()
    check_packaging.start()
    update_market_prices.start()
    reset_daily_stats.start()
    check_weapon_supplier_orders.start()
    cleanup_expired_robberies.start()

    cleanup_smuggling_gps.start()

    # Aggiungi il sistema contrabbando


# ========== SISTEMA CONTRABBANDO INTEGRATO ==========
# Aggiungi questo codice al tuo main.py dopo gli altri sistemi

import asyncio
from datetime import datetime, timedelta
import random
import json
import os

# File per i dati contrabbando
SMUGGLING_STATS_FILE = 'smuggling_stats.json'
SMUGGLING_SHIPMENTS_FILE = 'smuggling_shipments.json'

# ID del ruolo polizia per contrabbando (modifica qui il tuo ID)
SMUGGLING_POLICE_ROLE_ID = 1250240452985356288  # Imposta qui l'ID del ruolo polizia o lascia None per auto-detect


class ContrabandItem:
    def __init__(self, name, category, base_price, sell_min, sell_max, weight, risk_level):
        self.name = name
        self.category = category
        self.base_price = base_price
        self.sell_min = sell_min
        self.sell_max = sell_max
        self.weight = weight
        self.risk_level = risk_level


# Definizione degli oggetti di contrabbando
CONTRABAND_ITEMS = {
    # Risorse naturali e materie prime
    "avorio": ContrabandItem("Avorio", "Risorse Naturali", 15000, 25000, 35000, 10, 9),
    "corallo": ContrabandItem("Corallo Rosso", "Risorse Naturali", 8000, 12000, 18000, 5, 7),
    "pelli_esotiche": ContrabandItem("Pelli Esotiche", "Risorse Naturali", 10000, 16000, 24000, 8, 8),
    "mogano": ContrabandItem("Legname di Mogano", "Risorse Naturali", 6000, 9000, 14000, 15, 6),
    "teak": ContrabandItem("Legname di Teak", "Risorse Naturali", 5000, 8000, 12000, 15, 5),
    "diamanti_grezzi": ContrabandItem("Diamanti Grezzi", "Risorse Naturali", 20000, 30000, 45000, 2, 10),
    "coltan": ContrabandItem("Coltan", "Risorse Naturali", 12000, 18000, 27000, 6, 8),

    # Oggetti di lusso
    "gioielli_oro": ContrabandItem("Gioielli d'Oro", "Lusso", 18000, 25000, 38000, 3, 7),
    "gioielli_argento": ContrabandItem("Gioielli d'Argento", "Lusso", 8000, 12000, 18000, 4, 5),
    "platino": ContrabandItem("Lingotti di Platino", "Lusso", 25000, 35000, 50000, 5, 9),
    "rolex": ContrabandItem("Orologi di Lusso", "Lusso", 15000, 22000, 32000, 2, 8),
    "smartphone": ContrabandItem("Smartphone High-End", "Lusso", 3000, 4500, 6500, 1, 4),
    "laptop": ContrabandItem("Laptop Gaming", "Lusso", 4000, 6000, 8500, 3, 4),
    "droni": ContrabandItem("Droni Professionali", "Lusso", 5000, 7500, 11000, 4, 5),
    "borse_marca": ContrabandItem("Borse di Marca", "Lusso", 6000, 9000, 13000, 2, 6),
    "abbigliamento": ContrabandItem("Abbigliamento Griffato", "Lusso", 4000, 6000, 9000, 3, 5),

    # Beni ad alta tassazione
    "tabacco": ContrabandItem("Casse di Tabacco", "Alta Tassazione", 2000, 3200, 4800, 8, 3),
    "sigarette": ContrabandItem("Cartoni di Sigarette", "Alta Tassazione", 1500, 2400, 3600, 6, 3),
    "whisky": ContrabandItem("Whisky Pregiato", "Alta Tassazione", 3000, 4500, 6800, 10, 4),
    "cognac": ContrabandItem("Cognac Vintage", "Alta Tassazione", 4000, 6000, 9000, 8, 5),
    "tessuti_seta": ContrabandItem("Tessuti di Seta", "Alta Tassazione", 3500, 5200, 7800, 5, 4),
    "tessuti_cashmere": ContrabandItem("Tessuti Cashmere", "Alta Tassazione", 5000, 7500, 11000, 4, 5),
}

# Punti di ritiro e consegna GTA style
PICKUP_LOCATIONS = [
    "📍 **Porto di Los Santos** - Molo 14",
    "📍 **Aeroporto Internazionale** - Hangar 7",
    "📍 **Sandy Shores** - Deposito Abbandonato",
    "📍 **Paleto Bay** - Magazzino del Porto",
    "📍 **Grapeseed** - Fattoria McKenzie",
    "📍 **Chumash** - Parcheggio della Spiaggia",
    "📍 **La Mesa** - Deposito Industriale"
]

DELIVERY_LOCATIONS = [
    "🏢 **Del Perro** - Parcheggio del Beach Club",
    "🏢 **Vinewood Hills** - Villa Privata",
    "🏢 **Mirror Park** - Garage Sotterraneo",
    "🏢 **Vespucci** - Negozio di Pesca",
    "🏢 **Little Seoul** - Retro del Ristorante",
    "🏢 **La Puerta** - Cantiere Navale",
    "🏢 **Cypress Flats** - Capannone Industriale",
    "🏢 **Downtown** - Parcheggio del Grattacielo",
    "🏢 **Rockford Hills** - Boutique di Lusso"
]

# Variabili globali contrabbando
active_smuggling_shipments = {}
smuggling_user_stats = {}
smuggling_gps_trackers = {}  # Per tracciare i GPS attivi della polizia


# ========== FUNZIONI CONTRABBANDO ==========

def load_smuggling_stats():
    """Carica le statistiche degli utenti da file"""
    global smuggling_user_stats
    if os.path.exists(SMUGGLING_STATS_FILE):
        try:
            with open(SMUGGLING_STATS_FILE, 'r') as f:
                smuggling_user_stats = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            smuggling_user_stats = {}
    else:
        smuggling_user_stats = {}
    return smuggling_user_stats


def save_smuggling_stats():
    """Salva le statistiche degli utenti su file"""
    with open(SMUGGLING_STATS_FILE, 'w') as f:
        json.dump(smuggling_user_stats, f, indent=2)


def get_smuggling_user_stats(user_id):
    """Ottiene o crea le statistiche utente"""
    user_id = str(user_id)
    if user_id not in smuggling_user_stats:
        smuggling_user_stats[user_id] = {
            "completed_runs": 0,
            "total_spent": 0,
            "total_earned": 0,
            "times_caught": 0,
            "total_profit": 0
        }
    return smuggling_user_stats[user_id]


def generate_smuggling_shipment():
    """Genera un carico casuale di contrabbando"""
    num_crates = random.randint(3, 8)
    total_cost = 0
    shipment_items = []
    total_risk = 0

    for _ in range(num_crates):
        item_key = random.choice(list(CONTRABAND_ITEMS.keys()))
        item = CONTRABAND_ITEMS[item_key]
        quantity = random.randint(1, 5)

        crate_cost = item.base_price * quantity
        total_cost += crate_cost
        total_risk += item.risk_level * quantity

        shipment_items.append({
            "item": item_key,
            "quantity": quantity,
            "cost": crate_cost
        })

    # Calcola il prezzo fisso bilanciato (70-85% del valore medio di rivendita)
    estimated_value = sum([
        (CONTRABAND_ITEMS[crate["item"]].sell_min + CONTRABAND_ITEMS[crate["item"]].sell_max) / 2 * crate["quantity"]
        for crate in shipment_items
    ])

    fixed_price = int(estimated_value * random.uniform(0.70, 0.85))
    avg_risk = total_risk / sum([crate["quantity"] for crate in shipment_items])

    # Assegna punto di ritiro casuale
    pickup_location = random.choice(PICKUP_LOCATIONS)

    return {
        "items": shipment_items,
        "num_crates": num_crates,
        "fixed_price": fixed_price,
        "estimated_value": int(estimated_value),
        "risk_level": min(10, int(avg_risk)),
        "pickup_location": pickup_location,
        "delivery_location": None  # Verrà assegnato quando vende
    }


def calculate_smuggling_sale_price(shipment):
    """Calcola il prezzo di vendita finale del carico"""
    total_sale = 0
    for crate in shipment["items"]:
        item = CONTRABAND_ITEMS[crate["item"]]
        # Prezzo di vendita casuale tra min e max
        unit_price = random.uniform(item.sell_min, item.sell_max)
        total_sale += unit_price * crate["quantity"]

    return int(total_sale)


def get_smuggling_police_role(guild):
    """Ottiene il ruolo polizia per contrabbando"""
    if SMUGGLING_POLICE_ROLE_ID:
        return guild.get_role(SMUGGLING_POLICE_ROLE_ID)

    # Cerca ruoli comuni della polizia
    police_names = ["polizia", "police", "FDO", "fdo", "Polizia", "Police", "POLIZIA", "POLICE"]
    for name in police_names:
        role = discord.utils.get(guild.roles, name=name)
        if role:
            return role
    return None


# ========== VIEWS CONTRABBANDO ==========

class SmugglingMainView(discord.ui.View):
    def __init__(self, guild, user):
        super().__init__(timeout=300)
        self.guild = guild
        self.user = user

    @discord.ui.button(label='💼 Nuova Offerta', style=discord.ButtonStyle.primary, emoji='💼')
    async def new_offer(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("⚠️ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        user_id = str(interaction.user.id)

        # Controlla se l'utente ha già un carico attivo
        if user_id in active_smuggling_shipments:
            await interaction.response.send_message(
                "⚠️ Hai già un carico attivo! Consegnalo prima di comprarne un altro.", ephemeral=True)
            return

        # Genera un nuovo carico
        shipment = generate_smuggling_shipment()

        # Crea embed per la proposta
        embed = discord.Embed(
            title="💼 OFFERTA CONTRABBANDO",
            description="*Un contatto ti ha inviato una proposta...*",
            color=discord.Color.dark_blue()
        )
        embed.add_field(name="📦 Casse", value=f"**{shipment['num_crates']}** casse", inline=True)
        embed.add_field(name="💵 Prezzo", value=f"**€{shipment['fixed_price']:,}**", inline=True)
        embed.add_field(name="⚠️ Heat Level", value=f"{'🔥' * shipment['risk_level']}", inline=True)
        embed.add_field(
            name="🚛 Punto di Ritiro",
            value=shipment['pickup_location'],
            inline=False
        )
        embed.add_field(
            name="💰 Valore Stimato Rivendita",
            value=f"~€{shipment['estimated_value']:,}",
            inline=False
        )

        view = SmugglingOfferView(shipment, self.guild, interaction.user)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label='🚛 Vendi Carico', style=discord.ButtonStyle.green, emoji='🚛')
    async def sell_cargo(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("⚠️ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        user_id = str(interaction.user.id)

        if user_id not in active_smuggling_shipments:
            await interaction.response.send_message("❌ Non hai nessun carico! Accetta prima un'offerta.",
                                                    ephemeral=True)
            return

        shipment = active_smuggling_shipments[user_id]
        user_stats = get_smuggling_user_stats(interaction.user.id)

        # Assegna punto di consegna
        shipment['delivery_location'] = random.choice(DELIVERY_LOCATIONS)

        # Messaggio di inizio consegna
        embed = discord.Embed(
            title="🚛 CONSEGNA IN CORSO",
            description=f"**Destinazione:** {shipment['delivery_location']}",
            color=discord.Color.gold()
        )
        embed.add_field(name="📦 Carico", value=f"{shipment['num_crates']} casse", inline=True)
        embed.add_field(name="⚠️ Heat Level", value=f"{'🔥' * shipment['risk_level']}", inline=True)
        embed.set_footer(text="Trasporto in corso...")

        await interaction.response.send_message(embed=embed, ephemeral=True)

        # Attesa drammatica
        await asyncio.sleep(3)

        # Calcola se viene tracciato dalla polizia
        caught_chance = shipment['risk_level'] * 8  # Max 80% con rischio 10
        if random.randint(1, 100) <= caught_chance:
            # GPS ATTIVATO!
            user_stats['times_caught'] += 1

            # Imposta GPS tracker per 3 minuti
            smuggling_gps_trackers[user_id] = datetime.utcnow() + timedelta(minutes=3)

            # Allarme alla polizia
            police_role = get_smuggling_police_role(self.guild)
            police_mention = police_role.mention if police_role else "@Polizia"

            police_alert = discord.Embed(
                title="🚨 **ALLARME CONTRABBANDO** 🚨",
                description="**ATTIVITÀ CRIMINALE RILEVATA**",
                color=discord.Color.red()
            )
            police_alert.add_field(
                name="🎯 TARGET",
                value=f"{interaction.user.mention}\nDiscord ID: `{interaction.user.id}`",
                inline=False
            )
            police_alert.add_field(
                name="📡 GPS TRACKER",
                value="**✅ ATTIVO PER 3 MINUTI**\nIl sospetto può essere rintracciato!",
                inline=False
            )
            police_alert.add_field(
                name="🚛 ULTIMO AVVISTAMENTO",
                value=shipment['delivery_location'],
                inline=False
            )
            police_alert.set_footer(text=f"Sistema AntiCrimine • {datetime.utcnow().strftime('%H:%M:%S')}")

            # Manda l'allarme nel canale
            await interaction.channel.send(f"{police_mention} **INTERVENTO RICHIESTO!**", embed=police_alert)

            # Messaggio per il contrabbandiere
            embed = discord.Embed(
                title="⚠️ **SEI STATO TRACCIATO!**",
                description="**IL TUO GPS È STATO COMPROMESSO!**",
                color=discord.Color.red()
            )
            embed.add_field(
                name="📡 ALLARME POLIZIA",
                value="La polizia ha il tuo GPS per **3 MINUTI**!",
                inline=False
            )
            embed.add_field(name="❌ Carico Perso", value=f"{shipment['num_crates']} casse confiscate", inline=True)
            embed.add_field(name="📍 Ultima Posizione", value=shipment['delivery_location'], inline=True)
            embed.set_footer(text="FUGGI IMMEDIATAMENTE!")

            del active_smuggling_shipments[user_id]
            save_smuggling_stats()
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            # Vendita riuscita!
            sale_price = calculate_smuggling_sale_price(shipment)
            profit = sale_price - shipment['fixed_price']

            user_stats['completed_runs'] += 1
            user_stats['total_earned'] += sale_price
            user_stats['total_profit'] += profit

            embed = discord.Embed(
                title="💰 **CONSEGNA COMPLETATA**",
                description="Il carico è stato venduto con successo!",
                color=discord.Color.green()
            )

            embed.add_field(name="📍 Location", value=shipment['delivery_location'], inline=False)

            # Dettagli vendita
            details = ""
            for crate in shipment['items']:
                item = CONTRABAND_ITEMS[crate['item']]
                details += f"• {crate['quantity']}x {item.name}\n"

            embed.add_field(name="📦 Merce Venduta", value=details, inline=False)
            embed.add_field(name="💸 Investimento", value=f"€{shipment['fixed_price']:,}", inline=True)
            embed.add_field(name="💰 Incasso", value=f"**€{sale_price:,}**", inline=True)

            if profit > 0:
                embed.add_field(name="✅ PROFITTO", value=f"**+€{profit:,}**", inline=True)
            else:
                embed.add_field(name="❌ PERDITA", value=f"**-€{abs(profit):,}**", inline=True)

            del active_smuggling_shipments[user_id]
            save_smuggling_stats()
            await interaction.followup.send(embed=embed, ephemeral=True)

    @discord.ui.button(label='📦 Carico Attuale', style=discord.ButtonStyle.secondary, emoji='📦')
    async def current_cargo(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("⚠️ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        user_id = str(interaction.user.id)

        if user_id not in active_smuggling_shipments:
            await interaction.response.send_message("❌ Nessun carico attivo. Accetta prima un'offerta!", ephemeral=True)
            return

        shipment = active_smuggling_shipments[user_id]

        # Controlla se è tracciato
        is_tracked = user_id in smuggling_gps_trackers
        if is_tracked:
            time_left = (smuggling_gps_trackers[user_id] - datetime.utcnow()).total_seconds()
            tracking_status = f"🔴 **GPS COMPROMESSO** ({int(time_left)}s rimanenti)"
        else:
            tracking_status = "🟢 Non tracciato"

        embed = discord.Embed(
            title="📦 CARICO ATTUALE",
            color=discord.Color.red() if is_tracked else discord.Color.blue()
        )

        contents = ""
        for i, crate in enumerate(shipment['items'], 1):
            item = CONTRABAND_ITEMS[crate['item']]
            contents += f"**Cassa {i}:** {crate['quantity']}x {item.name}\n"

        embed.add_field(name="📋 Inventario", value=contents, inline=False)
        embed.add_field(name="💸 Valore Pagato", value=f"€{shipment['fixed_price']:,}", inline=True)
        embed.add_field(name="⚠️ Heat Level", value=f"{'🔥' * shipment['risk_level']}", inline=True)
        embed.add_field(name="📡 Status GPS", value=tracking_status, inline=False)
        embed.add_field(name="🚛 Punto Ritiro", value=shipment['pickup_location'], inline=False)

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label='📊 Statistiche', style=discord.ButtonStyle.gray, emoji='📊')
    async def stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("⚠️ Solo chi ha aperto il menu può usare questi bottoni!",
                                                    ephemeral=True)
            return

        user_stats = get_smuggling_user_stats(interaction.user.id)

        total_profit = user_stats['total_earned'] - user_stats['total_spent']
        success_rate = 0
        if user_stats['completed_runs'] + user_stats['times_caught'] > 0:
            success_rate = (user_stats['completed_runs'] / (
                        user_stats['completed_runs'] + user_stats['times_caught'])) * 100

        embed = discord.Embed(
            title=f"📊 Criminal Record - {interaction.user.name}",
            color=discord.Color.blue()
        )
        embed.add_field(name="✅ Consegne Riuscite", value=user_stats['completed_runs'], inline=True)
        embed.add_field(name="🚔 Volte Tracciato", value=user_stats['times_caught'], inline=True)
        embed.add_field(name="📈 Success Rate", value=f"{success_rate:.1f}%", inline=True)
        embed.add_field(name="💸 Totale Investito", value=f"€{user_stats['total_spent']:,}", inline=True)
        embed.add_field(name="💰 Totale Incassato", value=f"€{user_stats['total_earned']:,}", inline=True)

        if total_profit >= 0:
            embed.add_field(name="✅ Profitto Netto", value=f"€{total_profit:,}", inline=True)
        else:
            embed.add_field(name="❌ Perdita Netta", value=f"-€{abs(total_profit):,}", inline=True)

        await interaction.response.send_message(embed=embed, ephemeral=True)


class SmugglingOfferView(discord.ui.View):
    def __init__(self, shipment, guild, user):
        super().__init__(timeout=60)
        self.shipment = shipment
        self.guild = guild
        self.user = user

    @discord.ui.button(label='✅ Accetta', style=discord.ButtonStyle.green, emoji='✅')
    async def accept_offer(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id = str(interaction.user.id)

        # Salva il carico e aggiorna statistiche
        active_smuggling_shipments[user_id] = self.shipment
        user_stats = get_smuggling_user_stats(interaction.user.id)
        user_stats['total_spent'] += self.shipment['fixed_price']
        save_smuggling_stats()

        # Mostra il contenuto del carico
        embed = discord.Embed(
            title="📦 CARICO ACQUISTATO",
            description=f"Transazione completata: **€{self.shipment['fixed_price']:,}**",
            color=discord.Color.green()
        )

        contents = ""
        for i, crate in enumerate(self.shipment['items'], 1):
            item = CONTRABAND_ITEMS[crate['item']]
            contents += f"**Cassa {i}:** {crate['quantity']}x {item.name}\n"

        embed.add_field(name="📋 Inventario Carico", value=contents, inline=False)
        embed.add_field(
            name="🚛 ISTRUZIONI RITIRO",
            value=f"Vai a: {self.shipment['pickup_location']}\nCarica il furgone e usa il menu per vendere",
            inline=False
        )
        embed.add_field(name="⚠️ Heat Level", value=f"{'🔥' * self.shipment['risk_level']}", inline=True)
        embed.set_footer(text="Attenzione: più alto il heat, più rischi la polizia!")

        # Disabilita bottoni
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label='❌ Rifiuta', style=discord.ButtonStyle.red, emoji='❌')
    async def decline_offer(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="❌ Offerta Rifiutata",
            description="Il fornitore cercherà un altro compratore.",
            color=discord.Color.red()
        )

        # Disabilita bottoni
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)


# ========== COMANDI CONTRABBANDO ==========

@bot.command(name='contrabbando')
async def smuggling_menu(ctx):
    """Menu principale del sistema contrabbando"""

    embed = discord.Embed(
        title="🚛 Sistema Contrabbando - GTA Online RP",
        description="Trasporta carichi illegali per Los Santos!",
        color=discord.Color.dark_gold()
    )

    embed.add_field(
        name="🎮 Come funziona",
        value="1. Accetta un'offerta di contrabbando\n"
              "2. Paga il prezzo richiesto\n"
              "3. Ritira il carico al punto indicato\n"
              "4. Vendi il carico per profitto\n"
              "5. Rischia di essere tracciato dalla polizia!",
        inline=False
    )

    embed.add_field(
        name="⚠️ Sistema Rischio",
        value="• Rischio alto = più probabilità di GPS polizia\n"
              "• Se scatta l'allarme: 3 minuti di GPS attivo\n"
              "• La polizia può rintracciarti!",
        inline=False
    )

    embed.add_field(
        name="📍 Locations",
        value="• Punti ritiro: Porto, Aeroporto, Sandy Shores...\n"
              "• Punti consegna: Vinewood, Mirror Park, Downtown...",
        inline=False
    )

    view = SmugglingMainView(ctx.guild, ctx.author)
    await ctx.send(embed=embed, view=view)


@bot.command(name='gps_status')
async def gps_status(ctx):
    """Mostra chi è attualmente tracciato dalla polizia"""
    if not smuggling_gps_trackers:
        embed = discord.Embed(
            title="📡 GPS TRACKER STATUS",
            description="Nessun criminale tracciato al momento",
            color=discord.Color.green()
        )
    else:
        embed = discord.Embed(
            title="📡 GPS TRACKER ATTIVI",
            description="Criminali attualmente tracciati:",
            color=discord.Color.red()
        )

        for user_id, expiry_time in smuggling_gps_trackers.items():
            time_left = (expiry_time - datetime.utcnow()).total_seconds()
            if time_left > 0:
                user = ctx.guild.get_member(int(user_id))
                user_mention = user.mention if user else f"ID: {user_id}"
                embed.add_field(
                    name=f"🎯 {user_mention}",
                    value=f"⏱️ {int(time_left)}s rimanenti",
                    inline=True
                )

    await ctx.send(embed=embed)


@bot.command(name='stats_contrabbando')
async def smuggling_stats_command(ctx, member: discord.Member = None):
    """Mostra le statistiche di contrabbando"""
    target = member or ctx.author

    user_stats = get_smuggling_user_stats(target.id)

    total_profit = user_stats['total_earned'] - user_stats['total_spent']
    success_rate = 0
    if user_stats['completed_runs'] + user_stats['times_caught'] > 0:
        success_rate = (user_stats['completed_runs'] / (
                    user_stats['completed_runs'] + user_stats['times_caught'])) * 100

    embed = discord.Embed(
        title=f"📊 Criminal Record - {target.name}",
        color=discord.Color.blue()
    )
    embed.add_field(name="✅ Consegne Riuscite", value=user_stats['completed_runs'], inline=True)
    embed.add_field(name="🚔 Volte Tracciato", value=user_stats['times_caught'], inline=True)
    embed.add_field(name="📈 Success Rate", value=f"{success_rate:.1f}%", inline=True)
    embed.add_field(name="💸 Totale Investito", value=f"€{user_stats['total_spent']:,}", inline=True)
    embed.add_field(name="💰 Totale Incassato", value=f"€{user_stats['total_earned']:,}", inline=True)

    if total_profit >= 0:
        embed.add_field(name="✅ Profitto Netto", value=f"€{total_profit:,}", inline=True)
    else:
        embed.add_field(name="❌ Perdita Netta", value=f"-€{abs(total_profit):,}", inline=True)

    await ctx.send(embed=embed)


# ========== COMANDI ADMIN CONTRABBANDO ==========

@bot.command(name='set_smuggling_role')
@commands.has_permissions(administrator=True)
async def set_smuggling_police_role(ctx, role: discord.Role = None):
    """Imposta il ruolo polizia per il sistema contrabbando (admin)"""
    global SMUGGLING_POLICE_ROLE_ID

    if role is None:
        SMUGGLING_POLICE_ROLE_ID = None
        embed = discord.Embed(
            title="✅ Ruolo Contrabbando Rimosso",
            description="Il sistema cercherà automaticamente il ruolo polizia.",
            color=discord.Color.green()
        )
    else:
        SMUGGLING_POLICE_ROLE_ID = role.id
        embed = discord.Embed(
            title="✅ Ruolo Polizia Contrabbando Impostato",
            description=f"Il ruolo {role.mention} riceverà gli allarmi contrabbando.",
            color=discord.Color.green()
        )
        embed.add_field(name="🆔 ID Ruolo", value=f"`{role.id}`", inline=False)

    await ctx.send(embed=embed)


@bot.command(name='reset_contrabbando')
@commands.has_permissions(administrator=True)
async def reset_smuggling(ctx, member: discord.Member = None):
    """Resetta le statistiche di contrabbando (admin)"""

    if member:
        # Reset singolo utente
        user_id = str(member.id)
        if user_id in smuggling_user_stats:
            del smuggling_user_stats[user_id]
        if user_id in active_smuggling_shipments:
            del active_smuggling_shipments[user_id]
        if user_id in smuggling_gps_trackers:
            del smuggling_gps_trackers[user_id]

        save_smuggling_stats()

        embed = discord.Embed(
            title="✅ Reset Completato",
            description=f"Statistiche di {member.mention} resettate.",
            color=discord.Color.green()
        )
    else:
        # Reset completo
        smuggling_user_stats.clear()
        active_smuggling_shipments.clear()
        smuggling_gps_trackers.clear()
        save_smuggling_stats()

        embed = discord.Embed(
            title="✅ Reset Completo",
            description="Tutti i dati del sistema contrabbando sono stati resettati.",
            color=discord.Color.green()
        )

    await ctx.send(embed=embed)


@bot.command(name='add_smuggling_stats')
@commands.has_permissions(administrator=True)
async def add_smuggling_stats(ctx, member: discord.Member, stat_type: str, amount: int):
    """Modifica le statistiche di contrabbando di un utente (admin)"""

    valid_stats = ['completed_runs', 'total_spent', 'total_earned', 'times_caught']

    if stat_type not in valid_stats:
        await ctx.send(f"❌ Tipo di statistica non valido. Usa: {', '.join(valid_stats)}")
        return

    user_stats = get_smuggling_user_stats(member.id)
    old_value = user_stats[stat_type]
    user_stats[stat_type] += amount

    # Ricalcola profitto totale
    user_stats['total_profit'] = user_stats['total_earned'] - user_stats['total_spent']

    save_smuggling_stats()

    embed = discord.Embed(
        title="✅ Statistiche Modificate",
        description=f"Statistiche di {member.mention} aggiornate",
        color=discord.Color.green()
    )
    embed.add_field(name="📊 Statistica", value=stat_type, inline=True)
    embed.add_field(name="📈 Modifica", value=f"{old_value} → {user_stats[stat_type]} ({amount:+})", inline=True)

    await ctx.send(embed=embed)


@bot.command(name='contrabbando_attivi')
@commands.has_permissions(administrator=True)
async def active_smuggling_shipments_admin(ctx):
    """Mostra tutti i carichi di contrabbando attivi (admin)"""

    if not active_smuggling_shipments:
        embed = discord.Embed(
            title="📦 Carichi Attivi",
            description="Nessun carico di contrabbando attivo al momento.",
            color=discord.Color.gray()
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title="📦 Carichi di Contrabbando Attivi",
        description=f"Totale carichi attivi: {len(active_smuggling_shipments)}",
        color=discord.Color.orange()
    )

    for user_id, shipment in active_smuggling_shipments.items():
        user = ctx.guild.get_member(int(user_id))
        user_name = user.display_name if user else f"ID: {user_id}"

        # Controlla se è tracciato
        is_tracked = user_id in smuggling_gps_trackers
        tracking_status = "🔴 TRACCIATO" if is_tracked else "🟢 Non tracciato"

        embed.add_field(
            name=f"👤 {user_name}",
            value=f"**Casse:** {shipment['num_crates']}\n**Valore:** €{shipment['fixed_price']:,}\n**Heat:** {'🔥' * shipment['risk_level']}\n**GPS:** {tracking_status}",
            inline=True
        )

    await ctx.send(embed=embed)


# ========== HELP CONTRABBANDO ==========

@bot.command(name='help_contrabbando')
async def help_smuggling(ctx):
    """Guida completa al sistema contrabbando"""

    embed = discord.Embed(
        title="🚛 Guida Sistema Contrabbando",
        description="Guida completa al trasporto di merci illegali",
        color=discord.Color.dark_gold()
    )

    embed.add_field(
        name="👤 Comandi Utente",
        value="• `!contrabbando` - Menu principale interattivo\n"
              "• `!stats_contrabbando [@user]` - Statistiche contrabbando\n"
              "• `!gps_status` - Vedi criminali tracciati",
        inline=False
    )

    embed.add_field(
        name="👑 Comandi Admin",
        value="• `!set_smuggling_role @ruolo` - Imposta ruolo polizia\n"
              "• `!reset_contrabbando [@user]` - Reset statistiche\n"
              "• `!add_smuggling_stats @user tipo valore` - Modifica stats\n"
              "• `!contrabbando_attivi` - Vedi tutti i carichi attivi",
        inline=False
    )

    embed.add_field(
        name="💼 Come Funziona",
        value="1. Apri il menu con `!contrabbando`\n"
              "2. Accetta un'offerta dal fornitore\n"
              "3. Paga il prezzo richiesto\n"
              "4. Ritira il carico al punto indicato\n"
              "5. Vendi il carico per profitto\n"
              "6. Attento al GPS della polizia!",
        inline=False
    )

    embed.add_field(
        name="⚠️ Sistema Heat Level",
        value="• 🔥 = Rischio basso (8% GPS)\n"
              "• 🔥🔥🔥 = Rischio medio (24% GPS)\n"
              "• 🔥🔥🔥🔥🔥 = Rischio alto (40% GPS)\n"
              "• 🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥 = Rischio estremo (80% GPS)",
        inline=False
    )

    embed.add_field(
        name="📡 Sistema GPS Polizia",
        value="• Se vieni tracciato, la polizia ha il tuo GPS per 3 minuti\n"
              "• Riceveranno un allarme con la tua posizione\n"
              "• Il carico viene confiscato se tracciato\n"
              "• Usa `!gps_status` per vedere chi è tracciato",
        inline=False
    )

    embed.add_field(
        name="💰 Economia",
        value="• Paghi 70-85% del valore stimato\n"
              "• Puoi vendere per profitto o perdita\n"
              "• Carichi più rischiosi = profitti maggiori\n"
              "• Il prezzo di vendita è casuale tra min e max",
        inline=False
    )

    embed.add_field(
        name="📦 Tipi di Merce",
        value="• **Risorse Naturali:** Avorio, Corallo, Diamanti\n"
              "• **Lusso:** Gioielli, Orologi, Elettronica\n"
              "• **Alta Tassazione:** Tabacco, Alcolici, Tessuti",
        inline=False
    )

    embed.set_footer(text="Sistema integrato per il roleplay criminale")
    await ctx.send(embed=embed)


# ========== TASK AUTOMATICI CONTRABBANDO ==========

@tasks.loop(seconds=10)
async def cleanup_smuggling_gps():
    """Rimuove i GPS tracker scaduti"""
    current_time = datetime.utcnow()
    expired = []

    for user_id, expiry_time in smuggling_gps_trackers.items():
        if current_time >= expiry_time:
            expired.append(user_id)

    for user_id in expired:
        del smuggling_gps_trackers[user_id]


# ========== INIZIALIZZAZIONE SISTEMA CONTRABBANDO ==========

def initialize_smuggling_system():
    """Inizializza il sistema contrabbando"""
    global smuggling_user_stats

    # Carica statistiche
    smuggling_user_stats = load_smuggling_stats()

    print("✅ Sistema contrabbando inizializzato!")
    print(f"📊 Utenti registrati: {len(smuggling_user_stats)}")
    print(f"🚔 Controllo ruolo polizia: {'Attivo' if SMUGGLING_POLICE_ROLE_ID else 'Auto-detect'}")
    if SMUGGLING_POLICE_ROLE_ID:
        print(f"   ID Ruolo polizia: {SMUGGLING_POLICE_ROLE_ID}")


# ========== GESTIONE ERRORI CONTRABBANDO ==========

@set_smuggling_police_role.error
@reset_smuggling.error
@add_smuggling_stats.error
@active_smuggling_shipments_admin.error
async def smuggling_admin_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Permessi Insufficienti",
            description="Solo gli amministratori possono usare questo comando!",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)

# armi
# mdt

# ========== CONFIGURAZIONE ==========

# File per il database MDT
MDT_DATABASE_FILE = 'mdt_database.db'

# ID del ruolo polizia per MDT (modifica qui il tuo ID)
MDT_POLICE_ROLE_ID = 1250240452985356288  # Imposta qui l'ID del ruolo polizia
MDT_PANIC_CHANNEL_ID = 1403444217182687425  # ID del canale per panic alerts

# Configurazione bot


# ========== CLASSE DATABASE MDT ==========

class MDTDatabase:
    def __init__(self):
        self.conn = sqlite3.connect(MDT_DATABASE_FILE)
        self.create_tables()

    def create_tables(self):
        cursor = self.conn.cursor()

        # Tabella cittadini
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS cittadini
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY,
                           nome
                           TEXT,
                           cognome
                           TEXT,
                           data_nascita
                           TEXT,
                           indirizzo
                           TEXT,
                           telefono
                           TEXT,
                           foto_url
                           TEXT,
                           note
                           TEXT,
                           ricercato
                           BOOLEAN
                           DEFAULT
                           0,
                           reati_classe_a
                           INTEGER
                           DEFAULT
                           0,
                           mandato_ergastolo
                           BOOLEAN
                           DEFAULT
                           0,
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP
                       )
                       ''')

        # Tabella veicoli
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS veicoli
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY,
                           targa
                           TEXT
                           UNIQUE,
                           modello
                           TEXT,
                           colore
                           TEXT,
                           proprietario_id
                           INTEGER,
                           confiscato
                           BOOLEAN
                           DEFAULT
                           0,
                           ricercato
                           BOOLEAN
                           DEFAULT
                           0,
                           note
                           TEXT,
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           FOREIGN
                           KEY
                       (
                           proprietario_id
                       ) REFERENCES cittadini
                       (
                           id
                       )
                           )
                       ''')

        # Tabella reati
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS reati
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY,
                           nome
                           TEXT
                           UNIQUE,
                           categoria
                           TEXT,
                           multa_min
                           REAL,
                           multa_max
                           REAL,
                           prigione_min
                           INTEGER,
                           prigione_max
                           INTEGER,
                           punti_patente
                           INTEGER
                           DEFAULT
                           0,
                           descrizione
                           TEXT,
                           classe
                           TEXT
                           CHECK (
                           classe
                           IN
                       (
                           'A',
                           'B',
                           'C'
                       ))
                           )
                       ''')

        # Tabella arresti
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS arresti
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY,
                           cittadino_id
                           INTEGER,
                           reato_motivo
                           TEXT,
                           tempo_prigione
                           INTEGER,
                           luogo
                           TEXT,
                           agente_badge
                           TEXT,
                           agente_nome
                           TEXT,
                           data_arresto
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           data_rilascio
                           TIMESTAMP,
                           stato
                           TEXT
                           DEFAULT
                           'IN_CUSTODIA',
                           note
                           TEXT,
                           FOREIGN
                           KEY
                       (
                           cittadino_id
                       ) REFERENCES cittadini
                       (
                           id
                       )
                           )
                       ''')

        # Tabella pattuglie
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS pattuglie
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY,
                           nome_pattuglia
                           TEXT,
                           capo_pattuglia_badge
                           TEXT,
                           membri
                           TEXT,
                           veicolo
                           TEXT,
                           zona_assegnata
                           TEXT,
                           stato
                           TEXT
                           DEFAULT
                           'ATTIVA',
                           data_inizio
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           data_fine
                           TIMESTAMP,
                           note
                           TEXT
                       )
                       ''')

        # Tabella multe rapide
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS multe_rapide
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY,
                           cittadino_id
                           INTEGER,
                           veicolo_targa
                           TEXT,
                           reato_id
                           INTEGER,
                           importo
                           REAL,
                           luogo
                           TEXT,
                           agente_badge
                           TEXT,
                           agente_nome
                           TEXT,
                           note
                           TEXT,
                           stato
                           TEXT
                           DEFAULT
                           'NON_PAGATA',
                           data_multa
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           data_pagamento
                           TIMESTAMP,
                           FOREIGN
                           KEY
                       (
                           cittadino_id
                       ) REFERENCES cittadini
                       (
                           id
                       ),
                           FOREIGN KEY
                       (
                           reato_id
                       ) REFERENCES reati
                       (
                           id
                       )
                           )
                       ''')

        # Tabella dipendenti (agenti)
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS dipendenti
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY,
                           discord_id
                           TEXT
                           UNIQUE,
                           nome
                           TEXT,
                           grado
                           TEXT,
                           badge_number
                           TEXT
                           UNIQUE,
                           in_servizio
                           BOOLEAN
                           DEFAULT
                           0,
                           ore_servizio
                           INTEGER
                           DEFAULT
                           0,
                           specializzazione
                           TEXT,
                           ultimo_login
                           TIMESTAMP,
                           pattuglia_id
                           INTEGER
                       )
                       ''')

        # Inserisci reati predefiniti se la tabella è vuota
        cursor.execute("SELECT COUNT(*) FROM reati")
        if cursor.fetchone()[0] == 0:
            self.insert_default_crimes()

        self.conn.commit()

    def insert_default_crimes(self):
        cursor = self.conn.cursor()
        reati_predefiniti = [
            # CLASSE C - Reati minori
            ("Eccesso di velocità", "STRADALE", 50, 200, 0, 0, 2, "Superamento limiti di velocità", "C"),
            ("Parcheggio abusivo", "STRADALE", 25, 100, 0, 0, 0, "Sosta in area vietata", "C"),
            ("Disturbo quiete pubblica", "ORDINE PUBBLICO", 50, 300, 0, 0, 0, "Disturbo della quiete pubblica", "C"),

            # CLASSE B - Reati medi
            ("Guida senza patente", "STRADALE", 150, 500, 0, 1, 0, "Guida di veicolo senza patente valida", "B"),
            ("Furto", "CONTRO IL PATRIMONIO", 200, 5000, 2, 6, 0, "Furto di beni", "B"),
            ("Resistenza a pubblico ufficiale", "CONTRO LO STATO", 500, 3000, 2, 8, 0,
             "Resistenza alle forze dell'ordine", "B"),

            # CLASSE A - Reati gravi
            ("Rapina", "CONTRO LA PERSONA", 1000, 10000, 6, 18, 0, "Rapina a mano armata", "A"),
            ("Omicidio", "CONTRO LA PERSONA", 0, 0, 36, 60, 0, "Omicidio volontario", "A"),
            ("Spaccio di droga", "STUPEFACENTI", 2000, 15000, 12, 36, 0, "Traffico di sostanze stupefacenti", "A"),
        ]

        cursor.executemany("""
                           INSERT INTO reati (nome, categoria, multa_min, multa_max, prigione_min, prigione_max,
                                              punti_patente, descrizione, classe)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                           """, reati_predefiniti)

        self.conn.commit()


# Inizializza database
mdt_db = MDTDatabase()


# ========== VIEWS E BOTTONI ==========

class MDTMainView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)

    @discord.ui.button(label="🚔 Servizio", style=discord.ButtonStyle.primary, row=0)
    async def servizio_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(view=ServizioView(), ephemeral=True)

    @discord.ui.button(label="📋 Operazioni", style=discord.ButtonStyle.success, row=0)
    async def operazioni_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(view=OperazioniView(), ephemeral=True)

    @discord.ui.button(label="👥 Pattuglie", style=discord.ButtonStyle.secondary, row=0)
    async def pattuglie_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(view=PattuglieView(), ephemeral=True)

    @discord.ui.button(label="🚨 PANIC", style=discord.ButtonStyle.danger, row=1)
    async def panic_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Trova il ruolo polizia
        police_role = None
        if MDT_POLICE_ROLE_ID:
            police_role = interaction.guild.get_role(MDT_POLICE_ROLE_ID)
        else:
            for name in ["polizia", "police", "FDO"]:
                role = discord.utils.get(interaction.guild.roles, name=name)
                if role:
                    police_role = role
                    break

        # Invia alert panic
        panic_channel = interaction.channel
        if MDT_PANIC_CHANNEL_ID:
            panic_channel = interaction.guild.get_channel(MDT_PANIC_CHANNEL_ID)

        embed = discord.Embed(
            title="🚨🚨 PANIC BUTTON ATTIVATO 🚨🚨",
            description=f"**AGENTE IN PERICOLO!**\n{interaction.user.mention} ha richiesto BACKUP IMMEDIATO!",
            color=0xff0000
        )
        embed.add_field(name="📍 Canale", value=interaction.channel.mention, inline=True)
        embed.add_field(name="⏰ Ora", value=datetime.now().strftime("%H:%M:%S"), inline=True)
        embed.set_footer(text="TUTTE LE UNITÀ RISPONDANO IMMEDIATAMENTE")

        panic_msg = f"{police_role.mention if police_role else '@everyone'} **CODICE ROSSO!**"
        await panic_channel.send(panic_msg, embed=embed)
        await interaction.response.send_message("✅ PANIC ALERT INVIATO!", ephemeral=True)


class ServizioView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(label="✅ Entra in Servizio", style=discord.ButtonStyle.success)
    async def entra_servizio(self, interaction: discord.Interaction, button: discord.ui.Button):
        cursor = mdt_db.conn.cursor()
        discord_id = str(interaction.user.id)

        cursor.execute("SELECT * FROM dipendenti WHERE discord_id = ?", (discord_id,))
        agente = cursor.fetchone()

        if not agente:
            await interaction.response.send_message("❌ Devi prima registrarti come agente!", ephemeral=True)
            return

        cursor.execute(
            "UPDATE dipendenti SET in_servizio = 1, ultimo_login = CURRENT_TIMESTAMP WHERE discord_id = ?",
            (discord_id,)
        )
        mdt_db.conn.commit()

        embed = discord.Embed(
            title="✅ In Servizio",
            description=f"Agente **{agente[2]}** è ora in servizio",
            color=0x00ff00
        )
        embed.add_field(name="🔢 Badge", value=agente[4], inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="❌ Esci dal Servizio", style=discord.ButtonStyle.danger)
    async def esci_servizio(self, interaction: discord.Interaction, button: discord.ui.Button):
        cursor = mdt_db.conn.cursor()
        discord_id = str(interaction.user.id)

        cursor.execute(
            "UPDATE dipendenti SET in_servizio = 0, pattuglia_id = NULL WHERE discord_id = ?",
            (discord_id,)
        )
        mdt_db.conn.commit()

        embed = discord.Embed(
            title="👋 Fuori Servizio",
            description="Sei uscito dal servizio. Buon riposo!",
            color=0xffa500
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="📊 Stato Servizio", style=discord.ButtonStyle.secondary)
    async def stato_servizio(self, interaction: discord.Interaction, button: discord.ui.Button):
        cursor = mdt_db.conn.cursor()
        cursor.execute("SELECT nome, badge_number, grado FROM dipendenti WHERE in_servizio = 1")
        agenti = cursor.fetchall()

        embed = discord.Embed(
            title="👮 Agenti in Servizio",
            description=f"Totale: {len(agenti)} agenti",
            color=0x0099ff
        )

        for agente in agenti[:10]:
            embed.add_field(
                name=f"{agente[2]} {agente[0]}",
                value=f"Badge: {agente[1]}",
                inline=True
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)


class OperazioniView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(label="📝 Emetti Multa", style=discord.ButtonStyle.primary, row=0)
    async def multa_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(MultaModal())

    @discord.ui.button(label="🚔 Effettua Arresto", style=discord.ButtonStyle.danger, row=0)
    async def arresto_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ArrestoModal())

    @discord.ui.button(label="🎫 Gestione Licenze", style=discord.ButtonStyle.success, row=0)
    async def licenze_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(view=LicenzeView(), ephemeral=True)

    @discord.ui.button(label="🔍 Cerca Cittadino", style=discord.ButtonStyle.secondary, row=1)
    async def cerca_cittadino(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CercaCittadinoModal())

    @discord.ui.button(label="🚗 Cerca Veicolo", style=discord.ButtonStyle.secondary, row=1)
    async def cerca_veicolo(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CercaVeicoloModal())

    @discord.ui.button(label="📋 Lista Reati", style=discord.ButtonStyle.secondary, row=1)
    async def lista_reati(self, interaction: discord.Interaction, button: discord.ui.Button):
        cursor = mdt_db.conn.cursor()
        cursor.execute("SELECT id, nome, classe, multa_min, multa_max FROM reati ORDER BY classe, nome LIMIT 15")
        reati = cursor.fetchall()

        embed = discord.Embed(title="📋 Lista Reati", color=0x0099ff)

        for reato in reati:
            emoji = '🔴' if reato[2] == 'A' else '🟠' if reato[2] == 'B' else '🟡'
            multa = f"€{reato[3]}-{reato[4]}" if reato[3] > 0 else "N/A"
            embed.add_field(
                name=f"{emoji} ID:{reato[0]} - {reato[1]}",
                value=f"Classe {reato[2]} | {multa}",
                inline=False
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)


class LicenzeView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(label="➕ Rilascia Licenza", style=discord.ButtonStyle.success, row=0)
    async def rilascia_licenza(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RilasciaLicenzaModal())

    @discord.ui.button(label="🔍 Verifica Licenze", style=discord.ButtonStyle.primary, row=0)
    async def verifica_licenze(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(VerificaLicenzeModal())

    @discord.ui.button(label="⛔ Sospendi Licenza", style=discord.ButtonStyle.danger, row=0)
    async def sospendi_licenza(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(SospendiLicenzaModal())

    @discord.ui.button(label="📋 Tipi di Licenze", style=discord.ButtonStyle.secondary, row=1)
    async def tipi_licenze(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="🎫 Tipi di Licenze Disponibili",
            color=0x0099ff
        )

        licenze_tipi = [
            ("🚗 Patente B", "Guida autoveicoli", "Punti: 20"),
            ("🏍️ Patente A", "Guida motocicli", "Punti: 20"),
            ("🚚 Patente C", "Guida veicoli pesanti", "Punti: 20"),
            ("🔫 Porto d'Armi", "Detenzione armi da fuoco", "Validità: 1 anno"),
            ("✈️ Brevetto Volo", "Pilotaggio aeromobili", "Validità: 2 anni"),
            ("🚁 Brevetto Elicottero", "Pilotaggio elicotteri", "Validità: 2 anni"),
            ("⚓ Patente Nautica", "Conduzione natanti", "Validità: 10 anni"),
            ("🎣 Licenza Pesca", "Attività di pesca", "Validità: 1 anno"),
            ("🏗️ Licenza Edilizia", "Lavori di costruzione", "Validità: progetto")
        ]

        for nome, desc, info in licenze_tipi:
            embed.add_field(
                name=nome,
                value=f"{desc}\n*{info}*",
                inline=True
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="🚫 Revoca Licenza", style=discord.ButtonStyle.danger, row=1)
    async def revoca_licenza(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RevocaLicenzaModal())

    @discord.ui.button(label="📊 Report Licenze", style=discord.ButtonStyle.secondary, row=1)
    async def report_licenze(self, interaction: discord.Interaction, button: discord.ui.Button):
        cursor = mdt_db.conn.cursor()

        # Statistiche licenze
        cursor.execute("SELECT COUNT(*) FROM licenze WHERE stato = 'VALIDA'")
        valide = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM licenze WHERE stato = 'SOSPESA'")
        sospese = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM licenze WHERE stato = 'REVOCATA'")
        revocate = cursor.fetchone()[0]

        cursor.execute("""
                       SELECT tipo_licenza, COUNT(*)
                       FROM licenze
                       WHERE stato = 'VALIDA'
                       GROUP BY tipo_licenza
                       ORDER BY COUNT(*) DESC LIMIT 5
                       """)
        top_licenze = cursor.fetchall()

        embed = discord.Embed(
            title="📊 Report Sistema Licenze",
            color=0x0099ff
        )

        embed.add_field(
            name="📈 Statistiche Generali",
            value=f"✅ Valide: **{valide}**\n⚠️ Sospese: **{sospese}**\n🚫 Revocate: **{revocate}**",
            inline=False
        )

        if top_licenze:
            top_text = "\n".join([f"{i + 1}. {lic[0]}: **{lic[1]}**" for i, lic in enumerate(top_licenze)])
            embed.add_field(
                name="🏆 Top Licenze Attive",
                value=top_text,
                inline=False
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)


class PattuglieView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(label="➕ Crea Pattuglia", style=discord.ButtonStyle.success)
    async def crea_pattuglia(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CreaPattugliaModal())

    @discord.ui.button(label="👥 Unisciti a Pattuglia", style=discord.ButtonStyle.primary)
    async def unisciti_pattuglia(self, interaction: discord.Interaction, button: discord.ui.Button):
        cursor = mdt_db.conn.cursor()
        cursor.execute("SELECT id, nome_pattuglia, membri FROM pattuglie WHERE stato = 'ATTIVA'")
        pattuglie = cursor.fetchall()

        if not pattuglie:
            await interaction.response.send_message("❌ Nessuna pattuglia attiva", ephemeral=True)
            return

        view = PattugliaSelectView(pattuglie)
        await interaction.response.send_message("Seleziona una pattuglia:", view=view, ephemeral=True)

    @discord.ui.button(label="📊 Pattuglie Attive", style=discord.ButtonStyle.secondary)
    async def lista_pattuglie(self, interaction: discord.Interaction, button: discord.ui.Button):
        cursor = mdt_db.conn.cursor()
        cursor.execute("""
                       SELECT nome_pattuglia, capo_pattuglia_badge, membri, zona_assegnata
                       FROM pattuglie
                       WHERE stato = 'ATTIVA'
                       """)
        pattuglie = cursor.fetchall()

        embed = discord.Embed(
            title="🚔 Pattuglie Attive",
            description=f"Totale: {len(pattuglie)} pattuglie",
            color=0x0099ff
        )

        for patt in pattuglie[:5]:
            membri_count = len(patt[2].split(',')) if patt[2] else 0
            embed.add_field(
                name=f"🚓 {patt[0]}",
                value=f"Capo: {patt[1]}\nMembri: {membri_count}\nZona: {patt[3] or 'Non assegnata'}",
                inline=True
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="🛑 Termina Pattuglia", style=discord.ButtonStyle.danger)
    async def termina_pattuglia(self, interaction: discord.Interaction, button: discord.ui.Button):
        cursor = mdt_db.conn.cursor()
        discord_id = str(interaction.user.id)

        # Verifica se è capo pattuglia
        cursor.execute("SELECT badge_number FROM dipendenti WHERE discord_id = ?", (discord_id,))
        badge = cursor.fetchone()

        if not badge:
            await interaction.response.send_message("❌ Non sei registrato come agente", ephemeral=True)
            return

        cursor.execute("""
                       UPDATE pattuglie
                       SET stato     = 'TERMINATA',
                           data_fine = CURRENT_TIMESTAMP
                       WHERE capo_pattuglia_badge = ?
                         AND stato = 'ATTIVA'
                       """, (badge[0],))

        if cursor.rowcount > 0:
            mdt_db.conn.commit()
            await interaction.response.send_message("✅ Pattuglia terminata", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Non sei capo di una pattuglia attiva", ephemeral=True)


# ========== MODALS ==========

class MultaModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Emetti Multa")

        self.cittadino_id = discord.ui.TextInput(
            label="ID Cittadino",
            placeholder="Es: 1",
            required=True,
            max_length=10
        )
        self.add_item(self.cittadino_id)

        self.reato_id = discord.ui.TextInput(
            label="ID Reato",
            placeholder="Es: 1",
            required=True,
            max_length=10
        )
        self.add_item(self.reato_id)

        self.importo = discord.ui.TextInput(
            label="Importo Multa (€)",
            placeholder="Es: 500",
            required=True,
            max_length=10
        )
        self.add_item(self.importo)

        self.luogo = discord.ui.TextInput(
            label="Luogo",
            placeholder="Es: Via Roma",
            required=False,
            max_length=100
        )
        self.add_item(self.luogo)

    async def on_submit(self, interaction: discord.Interaction):
        cursor = mdt_db.conn.cursor()

        try:
            citt_id = int(self.cittadino_id.value)
            reato_id = int(self.reato_id.value)
            importo = float(self.importo.value)

            # Verifica cittadino
            cursor.execute("SELECT nome, cognome FROM cittadini WHERE id = ?", (citt_id,))
            cittadino = cursor.fetchone()
            if not cittadino:
                await interaction.response.send_message("❌ Cittadino non trovato!", ephemeral=True)
                return

            # Ottieni badge agente
            cursor.execute("SELECT badge_number FROM dipendenti WHERE discord_id = ?", (str(interaction.user.id),))
            badge = cursor.fetchone()

            # Inserisci multa
            cursor.execute("""
                           INSERT INTO multe_rapide (cittadino_id, reato_id, importo, luogo, agente_badge, agente_nome)
                           VALUES (?, ?, ?, ?, ?, ?)
                           """, (citt_id, reato_id, importo, self.luogo.value or "Non specificato",
                                 badge[0] if badge else "N/A", str(interaction.user)))

            mdt_db.conn.commit()
            multa_id = cursor.lastrowid

            embed = discord.Embed(
                title="✅ Multa Emessa",
                description=f"Multa #{multa_id} registrata",
                color=0x00ff00
            )
            embed.add_field(name="👤 Cittadino", value=f"{cittadino[0]} {cittadino[1]}", inline=True)
            embed.add_field(name="💰 Importo", value=f"€{importo}", inline=True)
            embed.add_field(name="📍 Luogo", value=self.luogo.value or "Non specificato", inline=True)

            await interaction.response.send_message(embed=embed, ephemeral=True)

        except ValueError:
            await interaction.response.send_message("❌ Valori non validi!", ephemeral=True)


class ArrestoModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Effettua Arresto")

        self.cittadino_id = discord.ui.TextInput(
            label="ID Cittadino",
            placeholder="Es: 1",
            required=True,
            max_length=10
        )
        self.add_item(self.cittadino_id)

        self.motivo = discord.ui.TextInput(
            label="Motivo Arresto",
            placeholder="Es: Rapina a mano armata",
            required=True,
            max_length=200
        )
        self.add_item(self.motivo)

        self.tempo = discord.ui.TextInput(
            label="Tempo Prigione (minuti)",
            placeholder="Es: 30",
            required=True,
            max_length=10
        )
        self.add_item(self.tempo)

        self.luogo = discord.ui.TextInput(
            label="Luogo Arresto",
            placeholder="Es: Piazza Centrale",
            required=False,
            max_length=100
        )
        self.add_item(self.luogo)

    async def on_submit(self, interaction: discord.Interaction):
        cursor = mdt_db.conn.cursor()

        try:
            citt_id = int(self.cittadino_id.value)
            tempo = int(self.tempo.value)

            # Verifica cittadino
            cursor.execute("SELECT nome, cognome FROM cittadini WHERE id = ?", (citt_id,))
            cittadino = cursor.fetchone()
            if not cittadino:
                await interaction.response.send_message("❌ Cittadino non trovato!", ephemeral=True)
                return

            # Ottieni badge agente
            cursor.execute("SELECT badge_number FROM dipendenti WHERE discord_id = ?", (str(interaction.user.id),))
            badge = cursor.fetchone()

            # Inserisci arresto
            cursor.execute("""
                           INSERT INTO arresti (cittadino_id, reato_motivo, tempo_prigione, luogo, agente_badge,
                                                agente_nome)
                           VALUES (?, ?, ?, ?, ?, ?)
                           """, (citt_id, self.motivo.value, tempo, self.luogo.value or "Non specificato",
                                 badge[0] if badge else "N/A", str(interaction.user)))

            mdt_db.conn.commit()
            arresto_id = cursor.lastrowid

            embed = discord.Embed(
                title="🚔 Arresto Effettuato",
                description=f"Arresto #{arresto_id} registrato",
                color=0xff0000
            )
            embed.add_field(name="👤 Arrestato", value=f"{cittadino[0]} {cittadino[1]}", inline=True)
            embed.add_field(name="⏱️ Tempo", value=f"{tempo} minuti", inline=True)
            embed.add_field(name="📍 Luogo", value=self.luogo.value or "Non specificato", inline=True)
            embed.add_field(name="📋 Motivo", value=self.motivo.value, inline=False)

            await interaction.response.send_message(embed=embed)

        except ValueError:
            await interaction.response.send_message("❌ Valori non validi!", ephemeral=True)


class CercaCittadinoModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Cerca Cittadino")

        self.nome = discord.ui.TextInput(
            label="Nome o Cognome",
            placeholder="Es: Mario o Rossi",
            required=True,
            max_length=50
        )
        self.add_item(self.nome)

    async def on_submit(self, interaction: discord.Interaction):
        cursor = mdt_db.conn.cursor()
        search = f"%{self.nome.value}%"

        cursor.execute("""
                       SELECT id, nome, cognome, ricercato, indirizzo
                       FROM cittadini
                       WHERE nome LIKE ?
                          OR cognome LIKE ? LIMIT 5
                       """, (search, search))

        risultati = cursor.fetchall()

        if not risultati:
            await interaction.response.send_message("❌ Nessun cittadino trovato", ephemeral=True)
            return

        embed = discord.Embed(
            title="🔍 Risultati Ricerca",
            description=f"Trovati {len(risultati)} cittadini",
            color=0x0099ff
        )

        for citt in risultati:
            status = "🚨 RICERCATO" if citt[3] else "✅ Pulito"
            embed.add_field(
                name=f"ID:{citt[0]} - {citt[1]} {citt[2]}",
                value=f"Status: {status}\nIndirizzo: {citt[4] or 'N/D'}",
                inline=False
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)


class CercaVeicoloModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Cerca Veicolo")

        self.targa = discord.ui.TextInput(
            label="Targa",
            placeholder="Es: AB123CD",
            required=True,
            max_length=20
        )
        self.add_item(self.targa)

    async def on_submit(self, interaction: discord.Interaction):
        cursor = mdt_db.conn.cursor()

        cursor.execute("""
                       SELECT v.*, c.nome, c.cognome
                       FROM veicoli v
                                LEFT JOIN cittadini c ON v.proprietario_id = c.id
                       WHERE v.targa LIKE ?
                       """, (f"%{self.targa.value}%",))

        veicolo = cursor.fetchone()

        if not veicolo:
            await interaction.response.send_message("❌ Veicolo non trovato", ephemeral=True)
            return

        proprietario = f"{veicolo[9]} {veicolo[10]}" if veicolo[9] else "Sconosciuto"
        status = "🚫 CONFISCATO" if veicolo[5] else "✅ Regolare"

        embed = discord.Embed(title="🚗 Veicolo Trovato", color=0x0099ff)
        embed.add_field(name="🔢 Targa", value=veicolo[1], inline=True)
        embed.add_field(name="🚙 Modello", value=veicolo[2] or "N/D", inline=True)
        embed.add_field(name="👤 Proprietario", value=proprietario, inline=True)
        embed.add_field(name="📊 Status", value=status, inline=True)

        await interaction.response.send_message(embed=embed, ephemeral=True)


class CreaPattugliaModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Crea Nuova Pattuglia")

        self.nome = discord.ui.TextInput(
            label="Nome Pattuglia",
            placeholder="Es: Alpha-1",
            required=True,
            max_length=50
        )
        self.add_item(self.nome)

        self.veicolo = discord.ui.TextInput(
            label="Veicolo Assegnato",
            placeholder="Es: Volante 12",
            required=False,
            max_length=50
        )
        self.add_item(self.veicolo)

        self.zona = discord.ui.TextInput(
            label="Zona di Pattuglia",
            placeholder="Es: Centro Città",
            required=False,
            max_length=100
        )
        self.add_item(self.zona)

    async def on_submit(self, interaction: discord.Interaction):
        cursor = mdt_db.conn.cursor()
        discord_id = str(interaction.user.id)

        # Ottieni badge del creatore
        cursor.execute("SELECT badge_number FROM dipendenti WHERE discord_id = ?", (discord_id,))
        badge = cursor.fetchone()

        if not badge:
            await interaction.response.send_message("❌ Devi essere registrato come agente", ephemeral=True)
            return

        # Crea pattuglia
        cursor.execute("""
                       INSERT INTO pattuglie (nome_pattuglia, capo_pattuglia_badge, membri, veicolo, zona_assegnata)
                       VALUES (?, ?, ?, ?, ?)
                       """, (self.nome.value, badge[0], badge[0], self.veicolo.value or None, self.zona.value or None))

        mdt_db.conn.commit()

        embed = discord.Embed(
            title="✅ Pattuglia Creata",
            description=f"Pattuglia **{self.nome.value}** creata con successo",
            color=0x00ff00
        )
        embed.add_field(name="👮 Capo Pattuglia", value=badge[0], inline=True)
        embed.add_field(name="🚔 Veicolo", value=self.veicolo.value or "Non assegnato", inline=True)
        embed.add_field(name="📍 Zona", value=self.zona.value or "Non assegnata", inline=True)

        await interaction.response.send_message(embed=embed)


class RilasciaLicenzaModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Rilascia Nuova Licenza")

        self.cittadino_id = discord.ui.TextInput(
            label="ID Cittadino",
            placeholder="Es: 1",
            required=True,
            max_length=10
        )
        self.add_item(self.cittadino_id)

        self.tipo = discord.ui.TextInput(
            label="Tipo Licenza",
            placeholder="Es: Patente B, Porto d'Armi, Brevetto Volo",
            required=True,
            max_length=50
        )
        self.add_item(self.tipo)

        self.numero = discord.ui.TextInput(
            label="Numero Licenza",
            placeholder="Es: AB123456 (lascia vuoto per auto-generare)",
            required=False,
            max_length=30
        )
        self.add_item(self.numero)

        self.validita = discord.ui.TextInput(
            label="Validità (giorni)",
            placeholder="Es: 365 per un anno",
            required=True,
            max_length=10
        )
        self.add_item(self.validita)

    async def on_submit(self, interaction: discord.Interaction):
        cursor = mdt_db.conn.cursor()

        try:
            citt_id = int(self.cittadino_id.value)
            validita_giorni = int(self.validita.value)

            # Verifica cittadino
            cursor.execute("SELECT nome, cognome FROM cittadini WHERE id = ?", (citt_id,))
            cittadino = cursor.fetchone()
            if not cittadino:
                await interaction.response.send_message("❌ Cittadino non trovato!", ephemeral=True)
                return

            # Genera numero licenza se non fornito
            numero_licenza = self.numero.value or f"LIC{random.randint(100000, 999999)}"

            # Calcola date
            data_rilascio = datetime.now().strftime("%Y-%m-%d")
            data_scadenza = (datetime.now() + timedelta(days=validita_giorni)).strftime("%Y-%m-%d")

            # Determina punti per patenti
            punti = 20 if "patente" in self.tipo.value.lower() else 0

            # Inserisci licenza
            cursor.execute("""
                           INSERT INTO licenze (cittadino_id, tipo_licenza, numero_licenza,
                                                data_rilascio, data_scadenza, stato, punti)
                           VALUES (?, ?, ?, ?, ?, 'VALIDA', ?)
                           """, (citt_id, self.tipo.value, numero_licenza, data_rilascio, data_scadenza, punti))

            mdt_db.conn.commit()

            embed = discord.Embed(
                title="✅ Licenza Rilasciata",
                description=f"Licenza rilasciata con successo",
                color=0x00ff00
            )
            embed.add_field(name="👤 Intestatario", value=f"{cittadino[0]} {cittadino[1]}", inline=True)
            embed.add_field(name="🎫 Tipo", value=self.tipo.value, inline=True)
            embed.add_field(name="📄 Numero", value=numero_licenza, inline=True)
            embed.add_field(name="📅 Rilascio", value=data_rilascio, inline=True)
            embed.add_field(name="⏰ Scadenza", value=data_scadenza, inline=True)
            if punti > 0:
                embed.add_field(name="🔢 Punti", value=str(punti), inline=True)

            await interaction.response.send_message(embed=embed)

        except ValueError:
            await interaction.response.send_message("❌ Valori non validi!", ephemeral=True)


class VerificaLicenzeModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Verifica Licenze Cittadino")

        self.cittadino_id = discord.ui.TextInput(
            label="ID Cittadino",
            placeholder="Es: 1",
            required=True,
            max_length=10
        )
        self.add_item(self.cittadino_id)

    async def on_submit(self, interaction: discord.Interaction):
        cursor = mdt_db.conn.cursor()

        try:
            citt_id = int(self.cittadino_id.value)

            # Verifica cittadino e licenze
            cursor.execute("""
                           SELECT c.nome,
                                  c.cognome,
                                  l.tipo_licenza,
                                  l.numero_licenza,
                                  l.data_scadenza,
                                  l.stato,
                                  l.punti
                           FROM cittadini c
                                    LEFT JOIN licenze l ON c.id = l.cittadino_id
                           WHERE c.id = ?
                           """, (citt_id,))

            risultati = cursor.fetchall()

            if not risultati:
                await interaction.response.send_message("❌ Cittadino non trovato!", ephemeral=True)
                return

            cittadino_nome = f"{risultati[0][0]} {risultati[0][1]}"

            embed = discord.Embed(
                title="🎫 Licenze Cittadino",
                description=f"**{cittadino_nome}** (ID: {citt_id})",
                color=0x0099ff
            )

            licenze_trovate = False
            for lic in risultati:
                if lic[2]:  # Se ha una licenza
                    licenze_trovate = True
                    # Determina emoji stato
                    stato_emoji = "✅" if lic[5] == "VALIDA" else "⚠️" if lic[5] == "SOSPESA" else "🚫"

                    # Verifica scadenza
                    scaduta = ""
                    if lic[4]:
                        data_scad = datetime.strptime(lic[4], "%Y-%m-%d")
                        if data_scad < datetime.now():
                            scaduta = " **[SCADUTA]**"

                    valore = f"Numero: {lic[3]}\nStato: {stato_emoji} {lic[5]}{scaduta}\nScadenza: {lic[4] or 'N/D'}"

                    # Aggiungi punti se è una patente
                    if lic[6] is not None:
                        valore += f"\nPunti: {lic[6]}/20"

                    embed.add_field(
                        name=f"📋 {lic[2]}",
                        value=valore,
                        inline=True
                    )

            if not licenze_trovate:
                embed.add_field(
                    name="❌ Nessuna Licenza",
                    value="Il cittadino non possiede licenze",
                    inline=False
                )

            await interaction.response.send_message(embed=embed, ephemeral=True)

        except ValueError:
            await interaction.response.send_message("❌ ID non valido!", ephemeral=True)


class SospendiLicenzaModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Sospendi Licenza")

        self.cittadino_id = discord.ui.TextInput(
            label="ID Cittadino",
            placeholder="Es: 1",
            required=True,
            max_length=10
        )
        self.add_item(self.cittadino_id)

        self.tipo = discord.ui.TextInput(
            label="Tipo Licenza da Sospendere",
            placeholder="Es: Patente B",
            required=True,
            max_length=50
        )
        self.add_item(self.tipo)

        self.motivo = discord.ui.TextInput(
            label="Motivo Sospensione",
            placeholder="Es: Eccesso di velocità reiterato",
            required=True,
            max_length=200
        )
        self.add_item(self.motivo)

        self.punti_decurtare = discord.ui.TextInput(
            label="Punti da Decurtare (solo per patenti)",
            placeholder="Es: 5 (lascia vuoto se non applicabile)",
            required=False,
            max_length=5
        )
        self.add_item(self.punti_decurtare)

    async def on_submit(self, interaction: discord.Interaction):
        cursor = mdt_db.conn.cursor()

        try:
            citt_id = int(self.cittadino_id.value)

            # Trova la licenza
            cursor.execute("""
                           SELECT l.id, l.tipo_licenza, l.stato, l.punti, c.nome, c.cognome
                           FROM licenze l
                                    JOIN cittadini c ON l.cittadino_id = c.id
                           WHERE l.cittadino_id = ?
                             AND LOWER(l.tipo_licenza) = LOWER(?)
                           """, (citt_id, self.tipo.value))

            licenza = cursor.fetchone()

            if not licenza:
                await interaction.response.send_message("❌ Licenza non trovata!", ephemeral=True)
                return

            # Gestisci punti patente
            nuovi_punti = licenza[3]
            if self.punti_decurtare.value and licenza[3] is not None:
                punti_da_togliere = int(self.punti_decurtare.value)
                nuovi_punti = max(0, licenza[3] - punti_da_togliere)

                # Se i punti arrivano a 0, sospendi automaticamente
                if nuovi_punti == 0:
                    cursor.execute("""
                                   UPDATE licenze
                                   SET stato = 'SOSPESA',
                                       punti = 0
                                   WHERE id = ?
                                   """, (licenza[0],))

                    embed = discord.Embed(
                        title="⛔ Licenza Sospesa",
                        description=f"Patente sospesa per esaurimento punti",
                        color=0xff0000
                    )
                else:
                    cursor.execute("""
                                   UPDATE licenze
                                   SET punti = ?
                                   WHERE id = ?
                                   """, (nuovi_punti, licenza[0]))

                    embed = discord.Embed(
                        title="⚠️ Punti Decurtati",
                        description=f"Decurtati {punti_da_togliere} punti",
                        color=0xffa500
                    )
            else:
                # Sospendi la licenza
                cursor.execute("""
                               UPDATE licenze
                               SET stato = 'SOSPESA'
                               WHERE id = ?
                               """, (licenza[0],))

                embed = discord.Embed(
                    title="⛔ Licenza Sospesa",
                    description=f"Licenza sospesa con successo",
                    color=0xff0000
                )

            mdt_db.conn.commit()

            embed.add_field(name="👤 Cittadino", value=f"{licenza[4]} {licenza[5]}", inline=True)
            embed.add_field(name="🎫 Licenza", value=licenza[1], inline=True)
            if licenza[3] is not None:
                embed.add_field(name="🔢 Punti Rimanenti", value=f"{nuovi_punti}/20", inline=True)
            embed.add_field(name="📋 Motivo", value=self.motivo.value, inline=False)

            await interaction.response.send_message(embed=embed)

        except ValueError:
            await interaction.response.send_message("❌ Valori non validi!", ephemeral=True)


class RevocaLicenzaModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Revoca Definitiva Licenza")

        self.cittadino_id = discord.ui.TextInput(
            label="ID Cittadino",
            placeholder="Es: 1",
            required=True,
            max_length=10
        )
        self.add_item(self.cittadino_id)

        self.tipo = discord.ui.TextInput(
            label="Tipo Licenza da Revocare",
            placeholder="Es: Porto d'Armi",
            required=True,
            max_length=50
        )
        self.add_item(self.tipo)

        self.motivo = discord.ui.TextInput(
            label="Motivo Revoca",
            placeholder="Es: Uso improprio dell'arma",
            required=True,
            max_length=200
        )
        self.add_item(self.motivo)

    async def on_submit(self, interaction: discord.Interaction):
        cursor = mdt_db.conn.cursor()

        try:
            citt_id = int(self.cittadino_id.value)

            # Trova e revoca la licenza
            cursor.execute("""
                           SELECT l.id, c.nome, c.cognome
                           FROM licenze l
                                    JOIN cittadini c ON l.cittadino_id = c.id
                           WHERE l.cittadino_id = ?
                             AND LOWER(l.tipo_licenza) = LOWER(?)
                           """, (citt_id, self.tipo.value))

            licenza = cursor.fetchone()

            if not licenza:
                await interaction.response.send_message("❌ Licenza non trovata!", ephemeral=True)
                return

            # Revoca la licenza
            cursor.execute("""
                           UPDATE licenze
                           SET stato = 'REVOCATA',
                               punti = 0
                           WHERE id = ?
                           """, (licenza[0],))

            mdt_db.conn.commit()

            embed = discord.Embed(
                title="🚫 Licenza Revocata",
                description=f"La licenza è stata revocata definitivamente",
                color=0x8b0000
            )
            embed.add_field(name="👤 Cittadino", value=f"{licenza[1]} {licenza[2]}", inline=True)
            embed.add_field(name="🎫 Tipo", value=self.tipo.value, inline=True)
            embed.add_field(name="📋 Motivo", value=self.motivo.value, inline=False)
            embed.set_footer(text="⚠️ La revoca è permanente e richiede nuovo esame per il rilascio")

            await interaction.response.send_message(embed=embed)

        except ValueError:
            await interaction.response.send_message("❌ ID non valido!", ephemeral=True)


class PattugliaSelectView(discord.ui.View):
    def __init__(self, pattuglie):
        super().__init__(timeout=60)

        options = []
        for patt in pattuglie[:25]:
            options.append(
                discord.SelectOption(
                    label=patt[1],
                    value=str(patt[0]),
                    description=f"Membri: {len(patt[2].split(',')) if patt[2] else 0}"
                )
            )

        select = discord.ui.Select(
            placeholder="Seleziona una pattuglia",
            options=options
        )
        select.callback = self.select_callback
        self.add_item(select)

    async def select_callback(self, interaction: discord.Interaction):
        cursor = mdt_db.conn.cursor()
        pattuglia_id = int(interaction.data['values'][0])

        # Ottieni badge agente
        cursor.execute("SELECT badge_number FROM dipendenti WHERE discord_id = ?", (str(interaction.user.id),))
        badge = cursor.fetchone()

        if not badge:
            await interaction.response.send_message("❌ Non sei registrato come agente", ephemeral=True)
            return

        # Aggiungi alla pattuglia
        cursor.execute("SELECT membri FROM pattuglie WHERE id = ?", (pattuglia_id,))
        membri = cursor.fetchone()[0]

        if badge[0] not in membri:
            nuovi_membri = f"{membri},{badge[0]}" if membri else badge[0]
            cursor.execute("UPDATE pattuglie SET membri = ? WHERE id = ?", (nuovi_membri, pattuglia_id))
            cursor.execute("UPDATE dipendenti SET pattuglia_id = ? WHERE discord_id = ?",
                           (pattuglia_id, str(interaction.user.id)))
            mdt_db.conn.commit()

            await interaction.response.send_message("✅ Ti sei unito alla pattuglia!", ephemeral=True)
        else:
            await interaction.response.send_message("⚠️ Sei già in questa pattuglia", ephemeral=True)


# ========== COMANDI BOT ==========

@bot.event
async def on_ready():
    print(f'🚔 {bot.user} è online!')
    print('📋 Sistema MDT v3.0 con Pattuglie caricato!')


@bot.command(name='mdt')
async def mdt_main(ctx):
    """Comando principale per accedere al sistema MDT"""
    # Verifica permessi
    police_role = None
    if MDT_POLICE_ROLE_ID:
        police_role = ctx.guild.get_role(MDT_POLICE_ROLE_ID)
    else:
        for name in ["polizia", "police", "FDO"]:
            role = discord.utils.get(ctx.guild.roles, name=name)
            if role:
                police_role = role
                break

    if police_role and police_role not in ctx.author.roles:
        await ctx.send("❌ Devi essere un membro delle forze dell'ordine!")
        return

    # Statistiche
    cursor = mdt_db.conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM cittadini")
    tot_cittadini = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM dipendenti WHERE in_servizio = 1")
    agenti_servizio = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM pattuglie WHERE stato = 'ATTIVA'")
    pattuglie_attive = cursor.fetchone()[0]

    embed = discord.Embed(
        title="🚔 SISTEMA MDT POLIZIA V3.0",
        description="**Mobile Data Terminal - Sistema Avanzato**",
        color=0x000080
    )

    embed.add_field(
        name="📊 STATISTICHE",
        value=f"👤 Cittadini: **{tot_cittadini}**\n👮 Agenti in servizio: **{agenti_servizio}**\n🚓 Pattuglie attive: **{pattuglie_attive}**",
        inline=False
    )

    embed.set_footer(text="Usa i bottoni per navigare nel sistema")

    view = MDTMainView()
    await ctx.send(embed=embed, view=view)


@bot.command(name='registra_agente')
async def registra_agente(ctx):
    """Registrati come agente di polizia"""
    cursor = mdt_db.conn.cursor()
    discord_id = str(ctx.author.id)

    # Controlla se già registrato
    cursor.execute("SELECT * FROM dipendenti WHERE discord_id = ?", (discord_id,))
    if cursor.fetchone():
        await ctx.send("⚠️ Sei già registrato come agente!")
        return

    # Genera badge
    badge = f"PD{random.randint(1000, 9999)}"

    # Registra agente
    cursor.execute("""
                   INSERT INTO dipendenti (discord_id, nome, grado, badge_number, in_servizio)
                   VALUES (?, ?, 'Agente', ?, 0)
                   """, (discord_id, ctx.author.display_name, badge))

    mdt_db.conn.commit()

    embed = discord.Embed(
        title="✅ Registrazione Completata",
        description=f"Benvenuto agente **{ctx.author.display_name}**!",
        color=0x00ff00
    )
    embed.add_field(name="🔢 Badge", value=badge, inline=True)
    embed.add_field(name="🎖️ Grado", value="Agente", inline=True)
    embed.set_footer(text="Usa !mdt per accedere al sistema")

    await ctx.send(embed=embed)


@bot.command(name='aggiungi_cittadino')
async def aggiungi_cittadino(ctx, nome: str, cognome: str, *, info: str = None):
    """Aggiungi un cittadino al database
    Uso: !aggiungi_cittadino Mario Rossi [info opzionali]
    """
    # Verifica permessi
    police_role = None
    if MDT_POLICE_ROLE_ID:
        police_role = ctx.guild.get_role(MDT_POLICE_ROLE_ID)
    else:
        for name in ["polizia", "police", "FDO"]:
            role = discord.utils.get(ctx.guild.roles, name=name)
            if role:
                police_role = role
                break

    if police_role and police_role not in ctx.author.roles:
        await ctx.send("❌ Devi essere un membro delle forze dell'ordine!")
        return

    cursor = mdt_db.conn.cursor()

    # Parsing info opzionali
    data_nascita = None
    indirizzo = None
    telefono = None

    if info:
        # Cerca pattern comuni nelle info
        import re

        # Cerca data (formato DD/MM/YYYY o DD-MM-YYYY)
        data_match = re.search(r'\d{2}[/-]\d{2}[/-]\d{4}', info)
        if data_match:
            data_nascita = data_match.group()

        # Cerca telefono (numeri di 9-10 cifre)
        tel_match = re.search(r'\d{9,10}', info)
        if tel_match:
            telefono = tel_match.group()

        # Il resto è considerato indirizzo
        indirizzo = info

    # Inserisci cittadino
    cursor.execute("""
                   INSERT INTO cittadini (nome, cognome, data_nascita, indirizzo, telefono)
                   VALUES (?, ?, ?, ?, ?)
                   """, (nome, cognome, data_nascita, indirizzo, telefono))

    mdt_db.conn.commit()
    cittadino_id = cursor.lastrowid

    embed = discord.Embed(
        title="✅ Cittadino Registrato",
        description=f"**{nome} {cognome}** aggiunto al database",
        color=0x00ff00
    )
    embed.add_field(name="🆔 ID Cittadino", value=cittadino_id, inline=True)
    embed.add_field(name="📍 Indirizzo", value=indirizzo or "Non specificato", inline=True)
    if telefono:
        embed.add_field(name="📱 Telefono", value=telefono, inline=True)

    embed.set_footer(text="Usa questo ID per rilasciare licenze o multe")

    await ctx.send(embed=embed)
#=========== Contrabando =======================


# File per salvare i dati dei turni di lavoro
WORK_SHIFTS_FILE = 'work_shifts.json'

# ========== CONFIGURAZIONE RUOLI E CANALI (MODIFICA QUESTI ID) ==========

# ID Ruoli (modifica con i tuoi ID)
WORK_ROLE_ID = None  # ID del ruolo lavoro
STAFF_ROLE_ID = 1398725623651762246  # ID del ruolo staff
BANDO_RESTRICTED_ROLE_ID = 1398724274155687947# ID del ruolo che non può scrivere quando bando è chiuso

# ID Canali (modifica con i tuoi ID)
BANDO_CHANNEL_ID = None  # ID del canale bandi


# ========== FUNZIONI UTILITY ==========

def load_work_shifts():
    """Carica i dati dei turni di lavoro"""
    if os.path.exists(WORK_SHIFTS_FILE):
        try:
            with open(WORK_SHIFTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {}
    return {}


def save_work_shifts(data):
    """Salva i dati dei turni di lavoro"""
    try:
        with open(WORK_SHIFTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Errore nel salvataggio turni: {e}")


# ========== COMANDI RP ==========

@bot.command(name='me')
async def me_command(ctx, *, azione):
    """Comando per azioni RP"""
    embed = discord.Embed(
        title="🎭 Azione RP",
        description=f"**{ctx.author.mention}** {azione}",
        color=discord.Color.blue(),
        timestamp=datetime.utcnow()
    )
    embed.set_author(
        name=f"{ctx.author.display_name}",
        icon_url=ctx.author.avatar.url if ctx.author.avatar else None
    )
    embed.set_footer(text="Sistema RP")

    await ctx.send(embed=embed)


@bot.command(name='sex')
async def sex_command(ctx, *, azione):
    """Comando per azioni RP sessuali (limitato ai canali NSFW)"""

    # Verifica se il canale è NSFW
    if not ctx.channel.is_nsfw():
        embed = discord.Embed(
            title="⚠️ Errore",
            description="Questo comando può essere usato solo in canali NSFW!",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed, delete_after=10)
        return

    embed = discord.Embed(
        title="🔞 Azione RP Adulti",
        description=f"**{ctx.author.mention}** {azione}",
        color=discord.Color.red(),
        timestamp=datetime.utcnow()
    )
    embed.set_author(
        name=f"{ctx.author.display_name}",
        icon_url=ctx.author.avatar.url if ctx.author.avatar else None
    )
    embed.set_footer(text="Sistema RP - Contenuto per adulti")

    await ctx.send(embed=embed)


# ========== COMANDI TURNI DI LAVORO ==========

@bot.command(name='inizio-turno')
async def inizio_turno(ctx):
    """Comando per iniziare il turno di lavoro"""

    # Carica i dati dei turni
    shifts_data = load_work_shifts()
    user_id = str(ctx.author.id)
    guild_id = str(ctx.guild.id)

    if guild_id not in shifts_data:
        shifts_data[guild_id] = {}

    # Verifica se l'utente ha già un turno attivo
    if user_id in shifts_data[guild_id]:
        embed = discord.Embed(
            title="⚠️ Turno Già Attivo",
            description=f"{ctx.author.mention}, hai già un turno di lavoro in corso!",
            color=discord.Color.orange()
        )
        embed.add_field(
            name="⏰ Iniziato alle",
            value=f"<t:{int(shifts_data[guild_id][user_id]['start_time'])}:F>",
            inline=False
        )
        await ctx.send(embed=embed)
        return

    # Registra l'inizio del turno
    start_time = datetime.utcnow().timestamp()
    shifts_data[guild_id][user_id] = {
        'start_time': start_time,
        'username': ctx.author.display_name
    }
    save_work_shifts(shifts_data)

    # Ottieni il ruolo lavoro se configurato
    work_role = None
    if WORK_ROLE_ID:
        work_role = ctx.guild.get_role(WORK_ROLE_ID)

    embed = discord.Embed(
        title="🟢 Turno di Lavoro Iniziato",
        description=f"**{ctx.author.mention}** ha iniziato il turno di lavoro!",
        color=discord.Color.green(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="👤 Dipendente",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="⏰ Ora di Inizio",
        value=f"<t:{int(start_time)}:F>",
        inline=True
    )

    if work_role:
        embed.add_field(
            name="💼 Reparto",
            value=work_role.mention,
            inline=True
        )

    embed.set_thumbnail(url=ctx.author.avatar.url if ctx.author.avatar else None)
    embed.set_footer(text="Sistema Gestione Turni")

    # Tagga il ruolo se configurato
    mention_text = ""
    if work_role:
        mention_text = f"{work_role.mention} "

    await ctx.send(content=mention_text, embed=embed)


@bot.command(name='fine-turno')
async def fine_turno(ctx):
    """Comando per terminare il turno di lavoro"""

    # Carica i dati dei turni
    shifts_data = load_work_shifts()
    user_id = str(ctx.author.id)
    guild_id = str(ctx.guild.id)

    if guild_id not in shifts_data or user_id not in shifts_data[guild_id]:
        embed = discord.Embed(
            title="⚠️ Nessun Turno Attivo",
            description=f"{ctx.author.mention}, non hai un turno di lavoro attivo!",
            color=discord.Color.orange()
        )
        await ctx.send(embed=embed)
        return

    # Calcola le ore lavorate
    start_time = shifts_data[guild_id][user_id]['start_time']
    end_time = datetime.utcnow().timestamp()
    worked_seconds = end_time - start_time
    worked_hours = worked_seconds / 3600

    # Formatta il tempo lavorato
    hours = int(worked_hours)
    minutes = int((worked_hours - hours) * 60)

    # Rimuovi il turno dai dati
    del shifts_data[guild_id][user_id]
    save_work_shifts(shifts_data)

    # Ottieni il ruolo lavoro se configurato
    work_role = None
    if WORK_ROLE_ID:
        work_role = ctx.guild.get_role(WORK_ROLE_ID)

    embed = discord.Embed(
        title="🔴 Turno di Lavoro Terminato",
        description=f"**{ctx.author.mention}** ha terminato il turno di lavoro!",
        color=discord.Color.red(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="👤 Dipendente",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="⏰ Durata Turno",
        value=f"**{hours}h {minutes}m**",
        inline=True
    )

    embed.add_field(
        name="📅 Periodo",
        value=f"<t:{int(start_time)}:t> - <t:{int(end_time)}:t>",
        inline=False
    )

    if work_role:
        embed.add_field(
            name="💼 Reparto",
            value=work_role.mention,
            inline=True
        )

    # Aggiungi badge in base alle ore lavorate
    if worked_hours >= 8:
        embed.add_field(name="🏆 Badge", value="⭐ Turno Completo (8+ ore)", inline=True)
    elif worked_hours >= 4:
        embed.add_field(name="🏆 Badge", value="✅ Buon Turno (4+ ore)", inline=True)
    else:
        embed.add_field(name="🏆 Badge", value="⏱️ Turno Breve", inline=True)

    embed.set_thumbnail(url=ctx.author.avatar.url if ctx.author.avatar else None)
    embed.set_footer(text="Sistema Gestione Turni")

    # Tagga il ruolo se configurato
    mention_text = ""
    if work_role:
        mention_text = f"{work_role.mention} "

    await ctx.send(content=mention_text, embed=embed)


# ========== COMANDI SESSIONI RP ==========

@bot.command(name='rp_on')
async def rp_on(ctx, *, host_info=None):
    """Comando per annunciare l'inizio di una sessione RP"""

    if not host_info:
        embed = discord.Embed(
            title="⚠️ Informazioni Mancanti",
            description="Specifica le informazioni sulla sessione!\n**Uso:** `!rp_on <informazioni sessione>`",
            color=discord.Color.orange()
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title="🎮 SESSIONE RP INIZIATA",
        description="**Una nuova sessione di roleplay è stata avviata!**",
        color=discord.Color.green(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="🎪 Host Sessione",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="📋 Informazioni",
        value=host_info,
        inline=False
    )

    embed.add_field(
        name="⏰ Orario Inizio",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=True
    )

    embed.add_field(
        name="🎯 Status",
        value="🟢 **ATTIVA**",
        inline=True
    )

    # Immagini RP a tema per l'inizio sessione


    embed.set_image(url="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExcnZqMWJlbTkxcnE0MGtxYjJ5b3BpMjNkbG5ma244Mmxmb2owdHk2MSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/0nvpAsvZ5nMaDv8hnJ/giphy.gif")
    embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/852899487292334080.png")
    embed.set_footer(text="Sistema RP • Divertitevi!")

    await ctx.send("@everyone 🎮 **NUOVA SESSIONE RP!**", embed=embed)


@bot.command(name='rp_off')
async def rp_off(ctx):
    """Comando per annunciare la fine di una sessione RP"""

    embed = discord.Embed(
        title="🛑 SESSIONE RP TERMINATA",
        description="**La sessione di roleplay è stata conclusa!**",
        color=discord.Color.red(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="🎪 Host Sessione",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="⏰ Orario Fine",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=True
    )

    embed.add_field(
        name="🎯 Status",
        value="🔴 **CONCLUSA**",
        inline=True
    )

    embed.add_field(
        name="📊 Feedback",
        value="🗳️ **Non dimenticare di partecipare al sondaggio di gradimento!**\n\nUsa il comando `!sondaggio_rp` per creare un sondaggio rapido.",
        inline=False
    )

    # Immagini RP a tema per la fine sessione



    embed.set_image(url="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExeHF4YTJseXA0MW80bjBidWsycnpsdThzN3U1ZjB1NmlwNzZmemppcSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/hIiDSlZbmd3jFkUiRc/giphy.gif")
    embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/852899487292334080.png")
    embed.set_footer(text="Sistema RP • Grazie per aver partecipato!")

    await ctx.send(embed=embed)


# ========== COMANDO SONDAGGIO RP ==========

@bot.command(name='sondaggio_rp')
async def sondaggio_rp(ctx, *, domanda=None):
    """Crea un sondaggio per feedback sulla sessione RP"""

    if not domanda:
        domanda = "Come è stata la sessione RP di oggi?"

    embed = discord.Embed(
        title="📊 SONDAGGIO SESSIONE RP",
        description=f"**{domanda}**",
        color=discord.Color.purple(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="🎯 Come Votare",
        value="Reagisci con l'emoji corrispondente al tuo voto:",
        inline=False
    )

    embed.add_field(
        name="Opzioni di Voto",
        value="✅ = Ci sono\n"
              "❌ = Non ci sono",
        inline=False
    )

    embed.add_field(
        name="📝 Votate per dare la vostra presenza ",
        value="Buon Divertimento!",
        inline=False
    )

    embed.set_author(
        name=f"Sondaggio creato da {ctx.author.display_name}",
        icon_url=ctx.author.avatar.url if ctx.author.avatar else None
    )

    embed.set_footer(text="Sistema Sondaggi RP • Il tuo feedback è importante!")

    # Invia il messaggio e aggiungi le reazioni
    message = await ctx.send(embed=embed)

    # Lista delle reazioni da aggiungere
    reactions = ['✅', '❌',]

    for reaction in reactions:
        await message.add_reaction(reaction)


# ========== COMANDI WHITELIST ==========

@bot.command(name='whitelist_passata')
async def whitelist_passata(ctx, utente: discord.Member, *, errori_corretti=None):
    """Comando per annunciare whitelist passata"""

    embed = discord.Embed(
        title="✅ WHITELIST APPROVATA",
        description="**Congratulazioni! La whitelist è stata superata con successo!**",
        color=discord.Color.green(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="🎉 Nuovo Membro",
        value=utente.mention,
        inline=True
    )

    embed.add_field(
        name="👨‍💼 Staff Responsabile",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="📅 Data Approvazione",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=False
    )

    if errori_corretti:
        embed.add_field(
            name="📝 Note/Correzioni Apportate",
            value=errori_corretti,
            inline=False
        )

    embed.add_field(
        name="🎊 Benvenuto!",
        value="Ti diamo il benvenuto nella nostra community! Leggi attentamente il regolamento e divertiti nel roleplay!",
        inline=False
    )

    embed.set_thumbnail(url=utente.avatar.url if utente.avatar else None)
    embed.set_footer(text="Sistema Whitelist")

    await ctx.send(embed=embed)


@bot.command(name='whitelist_non_passata')
async def whitelist_non_passata(ctx, utente: discord.Member, *, motivi):
    """Comando per annunciare whitelist non passata"""

    embed = discord.Embed(
        title="❌ WHITELIST NON APPROVATA",
        description="**La whitelist non è stata superata. Rivedi i punti indicati e riprova!**",
        color=discord.Color.red(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="👤 Candidato",
        value=utente.mention,
        inline=True
    )

    embed.add_field(
        name="👨‍💼 Staff Responsabile",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="📅 Data Valutazione",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=False
    )

    embed.add_field(
        name="📋 Errori da Correggere",
        value=motivi,
        inline=False
    )

    embed.add_field(
        name="🔄 Prossimi Passi",
        value="• Studia attentamente il regolamento\n• Correggi gli errori indicati\n• Riprova quando ti senti pronto\n• In caso di dubbi, contatta lo staff",
        inline=False
    )

    embed.set_thumbnail(url=utente.avatar.url if utente.avatar else None)
    embed.set_footer(text="Sistema Whitelist • Non arrenderti!")

    await ctx.send(embed=embed)


# ========== COMANDI GESTIONE BANDI ==========

@bot.command(name='b-chiuso')
async def bando_chiuso(ctx):
    """Comando per chiudere i bandi"""

    embed = discord.Embed(
        title="🔒 BANDO CHIUSO",
        description="**Il bando per le candidature è stato ufficialmente chiuso!**",
        color=discord.Color.red(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="📊 Status",
        value="🔴 **CHIUSO**",
        inline=True
    )

    embed.add_field(
        name="👨‍💼 Chiuso da",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="⏰ Data Chiusura",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=False
    )

    embed.add_field(
        name="📋 Informazioni",
        value="• Non è più possibile inviare candidature\n• Le candidature già inviate verranno valutate\n• Restate sintonizzati per i risultati",
        inline=False
    )

    embed.set_image(url="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExazV2cHp5NmUza3Y0a2FjMHQ2bnpvZHUyMnpnZjN0a2ZucDJ5bzZ0MiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/cWaibJ9jGn6QzwfBJe/giphy.gif")
    embed.set_footer(text="Sistema Gestione Bandi")

    # Rimuovi i permessi di scrittura al ruolo specificato nel canale bandi
    if BANDO_CHANNEL_ID and BANDO_RESTRICTED_ROLE_ID:
        channel = ctx.guild.get_channel(BANDO_CHANNEL_ID)
        role = ctx.guild.get_role(BANDO_RESTRICTED_ROLE_ID)

        if channel and role:
            try:
                await channel.set_permissions(role, send_messages=False)
                embed.add_field(
                    name="🔧 Permessi Aggiornati",
                    value=f"Il ruolo {role.mention} non può più scrivere in {channel.mention}",
                    inline=False
                )
            except discord.Forbidden:
                embed.add_field(
                    name="⚠️ Errore Permessi",
                    value="Non ho i permessi necessari per modificare i permessi del canale",
                    inline=False
                )

    await ctx.send(embed=embed)


@bot.command(name='b-aperto')
async def bando_aperto(ctx):
    """Comando per aprire i bandi"""

    embed = discord.Embed(
        title="🟢 BANDO APERTO",
        description="**Il bando per le candidature è ora ufficialmente aperto!**",
        color=discord.Color.green(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="📊 Status",
        value="🟢 **APERTO**",
        inline=True
    )

    embed.add_field(
        name="👨‍💼 Aperto da",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="⏰ Data Apertura",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=False
    )

    embed.add_field(
        name="📋 Come Candidarsi",
        value="• Leggi attentamente il bando\n• Compila la candidatura seguendo il formato\n• Invia la tua candidatura nel canale dedicato\n• Attendi pazientemente la valutazione",
        inline=False
    )

    embed.add_field(
        name="🎯 Requisiti",
        value="• Rispetto del regolamento\n• Candidatura completa e dettagliata\n• Serietà e professionalità",
        inline=False
    )

    embed.set_image(url="https://media1.giphy.com/media/v1.Y2lkPTc5MGI3NjExZThtdWFuamJ5ZHluN2xtb2Z4czdlcnJsM21ldXhreWl3cTE1NGE1ciZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/PLL0cHJfyEDjHDdPzg/giphy.gif")
    embed.set_footer(text="Sistema Gestione Bandi • In bocca al lupo!")

    # Ripristina i permessi di scrittura al ruolo specificato nel canale bandi
    if BANDO_CHANNEL_ID and BANDO_RESTRICTED_ROLE_ID:
        channel = ctx.guild.get_channel(BANDO_CHANNEL_ID)
        role = ctx.guild.get_role(BANDO_RESTRICTED_ROLE_ID)

        if channel and role:
            try:
                await channel.set_permissions(role, send_messages=True)
                embed.add_field(
                    name="🔧 Permessi Aggiornati",
                    value=f"Il ruolo {role.mention} può ora scrivere in {channel.mention}",
                    inline=False
                )
            except discord.Forbidden:
                embed.add_field(
                    name="⚠️ Errore Permessi",
                    value="Non ho i permessi necessari per modificare i permessi del canale",
                    inline=False
                )

    await ctx.send(embed=embed)


@bot.command(name='b_accettato')
async def bando_accettato(ctx, utente: discord.Member, *, note=None):
    """Comando per annunciare bando accettato"""

    embed = discord.Embed(
        title="🎉 CANDIDATURA ACCETTATA",
        description="**Congratulazioni! La tua candidatura è stata accettata!**",
        color=discord.Color.green(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="🎊 Nuovo Membro",
        value=utente.mention,
        inline=True
    )

    embed.add_field(
        name="👨‍💼 Valutata da",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="📅 Data Accettazione",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=False
    )

    if note:
        embed.add_field(
            name="📝 Note",
            value=note,
            inline=False
        )

    embed.add_field(
        name="🎯 Prossimi Passi",
        value="• Leggi il regolamento interno\n• Contatta il responsabile per l'orientamento\n• Inizia il tuo percorso con noi!",
        inline=False
    )

    embed.set_thumbnail(url=utente.avatar.url if utente.avatar else None)
    embed.set_footer(text="Sistema Gestione Bandi")

    await ctx.send(embed=embed)


@bot.command(name='b_rifiutato')
async def bando_rifiutato(ctx, utente: discord.Member, *, motivi):
    """Comando per annunciare bando rifiutato"""

    embed = discord.Embed(
        title="❌ CANDIDATURA RIFIUTATA",
        description="**La candidatura non è stata accettata per i motivi indicati.**",
        color=discord.Color.red(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="👤 Candidato",
        value=utente.mention,
        inline=True
    )

    embed.add_field(
        name="👨‍💼 Valutata da",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="📅 Data Valutazione",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=False
    )

    embed.add_field(
        name="📋 Motivi del Rifiuto",
        value=motivi,
        inline=False
    )

    embed.add_field(
        name="🔄 Possibilità Future",
        value="• Migliora i punti indicati\n• Acquisisci più esperienza\n• Riprova nei prossimi bandi\n• Non arrenderti!",
        inline=False
    )

    embed.set_thumbnail(url=utente.avatar.url if utente.avatar else None)
    embed.set_footer(text="Sistema Gestione Bandi")

    await ctx.send(embed=embed)


# ========== SISTEMA ASSISTENZA SEMPLIFICATO ==========

@bot.command(name='assistenza')
async def assistenza_command(ctx, utente: discord.Member, *, motivo):
    """Comando per richiedere assistenza - invia un embed nel canale corrente"""

    # Genera un ID assistenza a 3 cifre
    assistenza_id = f"{random.randint(100, 999)}"

    embed = discord.Embed(
        title="🎫 RICHIESTA ASSISTENZA",
        description="**È stata richiesta assistenza per un utente**",
        color=discord.Color.blue(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="🆔 Numero Assistenza",
        value=f"**#{assistenza_id}**",
        inline=True
    )

    embed.add_field(
        name="👤 Utente che Richiede Assistenza",
        value=utente.mention,
        inline=True
    )

    embed.add_field(
        name="👨‍💼 Segnalato da",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="📍 Canale",
        value=ctx.channel.mention,
        inline=True
    )

    embed.add_field(
        name="⏰ Data Richiesta",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=True
    )

    embed.add_field(
        name="📋 Motivo",
        value=motivo,
        inline=False
    )

    embed.add_field(
        name="📊 Status",
        value="🟡 **IN ATTESA** - Uno staff member interverrà appena possibile",
        inline=False
    )

    embed.add_field(
        name="⚠️ Importante",
        value=f"**Conserva il numero #{assistenza_id}** per riferimento nell'esito",
        inline=False
    )

    embed.set_thumbnail(url=utente.avatar.url if utente.avatar else None)
    embed.set_footer(text=f"Sistema Assistenza • ID: #{assistenza_id}")

    # Ottieni il ruolo staff se configurato
    staff_role = None
    if STAFF_ROLE_ID:
        staff_role = ctx.guild.get_role(STAFF_ROLE_ID)

    # Tagga lo staff se configurato
    mention_text = ""
    if staff_role:
        mention_text = f"{staff_role.mention} 🚨 **ASSISTENZA RICHIESTA #{assistenza_id}**"

    await ctx.send(content=mention_text, embed=embed)


@bot.command(name='esito_assistenza')
async def esito_assistenza(ctx, assistenza_id: str, utente: discord.Member, staff_responsabile: discord.Member, *,
                           esito):
    """Comando per dare l'esito di una richiesta di assistenza
    Uso: !esito_assistenza <ID> @utente @staff <esito>"""

    # Rimuovi il # se presente nell'ID
    assistenza_id = assistenza_id.replace('#', '')

    # Verifica che l'ID sia valido (3 cifre)
    if not assistenza_id.isdigit() or len(assistenza_id) != 3:
        embed = discord.Embed(
            title="⚠️ ID Non Valido",
            description="L'ID assistenza deve essere un numero a 3 cifre!",
            color=discord.Color.orange()
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title="✅ ESITO ASSISTENZA",
        description="**L'assistenza è stata fornita con successo**",
        color=discord.Color.green(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="🆔 Numero Assistenza",
        value=f"**#{assistenza_id}**",
        inline=True
    )

    embed.add_field(
        name="👤 Utente Assistito",
        value=utente.mention,
        inline=True
    )

    embed.add_field(
        name="👨‍💼 Staff Responsabile",
        value=staff_responsabile.mention,
        inline=True
    )

    embed.add_field(
        name="👑 Supervisionato da",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="📊 Esito",
        value=esito,
        inline=False
    )

    embed.add_field(
        name="✅ Risolto il",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=False
    )

    embed.set_thumbnail(url=utente.avatar.url if utente.avatar else None)
    embed.set_footer(text=f"Sistema Assistenza • Caso #{assistenza_id} Risolto")

    await ctx.send(embed=embed)
#=========== anonimo ===========
# File per i dati messaggi anonimi
ANONYMOUS_FILE = 'anonymous_messages.json'

# ID del ruolo admin che può vedere chi ha scritto messaggi anonimi (modifica qui)
ANONYMOUS_ADMIN_ROLE_ID = None  # Imposta l'ID del ruolo admin o lascia None

# Canali dove è permesso l'uso dell'anonimo (lascia vuoto per permettere ovunque)
ANONYMOUS_ALLOWED_CHANNELS = []  # Es: [123456789, 987654321]

# Cooldown messaggi anonimi (in secondi)
ANONYMOUS_COOLDOWN = 1  # 5 minuti

# Dizionario per tracciare i cooldown
anonymous_cooldowns = {}


# ========== FUNZIONI UTILITY ANONIMO ==========

def load_anonymous_data():
    """Carica i dati dei messaggi anonimi"""
    if os.path.exists(ANONYMOUS_FILE):
        try:
            with open(ANONYMOUS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {}
    return {}


def save_anonymous_data(data):
    """Salva i dati dei messaggi anonimi"""
    try:
        with open(ANONYMOUS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Errore nel salvataggio dati anonimi: {e}")


def generate_anonymous_id():
    """Genera un ID anonimo univoco"""
    return f"ANON-{secrets.randbelow(9000) + 1000}"


def check_anonymous_cooldown(user_id):
    """Controlla se l'utente è in cooldown"""
    if user_id in anonymous_cooldowns:
        time_left = anonymous_cooldowns[user_id] - datetime.utcnow().timestamp()
        if time_left > 0:
            return True, int(time_left)
    return False, 0


def set_anonymous_cooldown(user_id):
    """Imposta il cooldown per l'utente"""
    anonymous_cooldowns[user_id] = datetime.utcnow().timestamp() + ANONYMOUS_COOLDOWN


def check_anonymous_permissions(ctx):
    """Controlla se l'utente può usare l'anonimo in questo canale"""
    if not ANONYMOUS_ALLOWED_CHANNELS:
        return True  # Permesso ovunque se la lista è vuota
    return ctx.channel.id in ANONYMOUS_ALLOWED_CHANNELS


def hash_user_id(user_id):
    """Crea un hash dell'ID utente per la privacy"""
    return hashlib.sha256(str(user_id).encode()).hexdigest()[:16]


# ========== COMANDI ANONIMO ==========

@bot.command(name='anonimo', aliases=['anon'])
async def anonymous_message(ctx, *, messaggio=None):
    """Invia un messaggio anonimo
    Uso: !anonimo <messaggio>"""

    # Elimina subito il comando per privacy
    try:
        await ctx.message.delete()
    except:
        pass

    if not messaggio:
        embed = discord.Embed(
            title="❌ Messaggio Vuoto",
            description="Devi specificare un messaggio da inviare!\n**Uso:** `!anonimo <messaggio>`",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    # Controlla permessi canale
    if not check_anonymous_permissions(ctx):
        embed = discord.Embed(
            title="🚫 Canale Non Permesso",
            description="Non puoi usare messaggi anonimi in questo canale!",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    # Controlla cooldown
    in_cooldown, time_left = check_anonymous_cooldown(ctx.author.id)
    if in_cooldown:
        minutes = time_left // 60
        seconds = time_left % 60
        embed = discord.Embed(
            title="⏰ Cooldown Attivo",
            description=f"Devi aspettare ancora **{minutes}m {seconds}s** prima di inviare un altro messaggio anonimo!",
            color=discord.Color.orange()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    # Controlla lunghezza messaggio
    if len(messaggio) > 1500:
        embed = discord.Embed(
            title="📝 Messaggio Troppo Lungo",
            description="Il messaggio non può superare i 1500 caratteri!",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    # Genera ID anonimo
    anon_id = generate_anonymous_id()

    # Salva i dati per gli admin
    anonymous_data = load_anonymous_data()
    anonymous_data[anon_id] = {
        'user_id': ctx.author.id,
        'username': ctx.author.name,
        'display_name': ctx.author.display_name,
        'guild_id': ctx.guild.id,
        'channel_id': ctx.channel.id,
        'message': messaggio,
        'timestamp': datetime.utcnow().isoformat(),
        'user_hash': hash_user_id(ctx.author.id)
    }
    save_anonymous_data(anonymous_data)

    # Imposta cooldown
    set_anonymous_cooldown(ctx.author.id)

    # Crea embed messaggio anonimo
    embed = discord.Embed(
        title="👤 Messaggio Anonimo",
        description=messaggio,
        color=discord.Color.dark_gray(),
        timestamp=datetime.utcnow()
    )

    embed.add_field(
        name="🆔 ID Messaggio",
        value=f"`{anon_id}`",
        inline=True
    )

    embed.add_field(
        name="📍 Canale",
        value=ctx.channel.mention,
        inline=True
    )

    embed.add_field(
        name="🔒 Privacy",
        value="Identità protetta",
        inline=True
    )

    # Aggiungi avatar anonimo
    embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/735395698315059210.png")
    embed.set_footer(text=f"Sistema Anonimo • ID: {anon_id}")

    # Invia il messaggio
    await ctx.send(embed=embed)


@bot.command(name='anonimo_dm', aliases=['anon_dm'])
async def anonymous_dm(ctx, utente: discord.Member, *, messaggio=None):
    """Invia un messaggio anonimo in DM ad un utente
    Uso: !anonimo_dm @utente <messaggio>"""

    # Elimina subito il comando per privacy
    try:
        await ctx.message.delete()
    except:
        pass

    if not messaggio:
        embed = discord.Embed(
            title="❌ Messaggio Vuoto",
            description="Devi specificare un messaggio da inviare!\n**Uso:** `!anonimo_dm @utente <messaggio>`",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    # Controlla se sta provando a mandare a se stesso
    if utente.id == ctx.author.id:
        embed = discord.Embed(
            title="🚫 Errore",
            description="Non puoi inviare messaggi anonimi a te stesso!",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    # Controlla cooldown
    in_cooldown, time_left = check_anonymous_cooldown(ctx.author.id)
    if in_cooldown:
        minutes = time_left // 60
        seconds = time_left % 60
        embed = discord.Embed(
            title="⏰ Cooldown Attivo",
            description=f"Devi aspettare ancora **{minutes}m {seconds}s** prima di inviare un altro messaggio anonimo!",
            color=discord.Color.orange()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    # Genera ID anonimo
    anon_id = generate_anonymous_id()

    # Salva i dati per gli admin
    anonymous_data = load_anonymous_data()
    anonymous_data[anon_id] = {
        'user_id': ctx.author.id,
        'username': ctx.author.name,
        'display_name': ctx.author.display_name,
        'target_user_id': utente.id,
        'target_username': utente.name,
        'guild_id': ctx.guild.id,
        'channel_id': ctx.channel.id,
        'message': messaggio,
        'timestamp': datetime.utcnow().isoformat(),
        'type': 'dm',
        'user_hash': hash_user_id(ctx.author.id)
    }
    save_anonymous_data(anonymous_data)

    # Imposta cooldown
    set_anonymous_cooldown(ctx.author.id)

    # Crea embed per il DM
    dm_embed = discord.Embed(
        title="💌 Messaggio Anonimo Ricevuto",
        description=messaggio,
        color=discord.Color.purple(),
        timestamp=datetime.utcnow()
    )

    dm_embed.add_field(
        name="📨 Provenienza",
        value=f"Server: **{ctx.guild.name}**",
        inline=True
    )

    dm_embed.add_field(
        name="🆔 ID Messaggio",
        value=f"`{anon_id}`",
        inline=True
    )

    dm_embed.add_field(
        name="⚠️ Importante",
        value="Se questo messaggio contiene contenuti inappropriati, contatta subito lo staff del server!",
        inline=False
    )

    dm_embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/735395698315059210.png")
    dm_embed.set_footer(text=f"Sistema Messaggi Anonimi • ID: {anon_id}")

    # Prova a inviare il DM
    try:
        await utente.send(embed=dm_embed)

        # Conferma al mittente
        confirm_embed = discord.Embed(
            title="✅ Messaggio Inviato",
            description=f"Il tuo messaggio anonimo è stato inviato a **{utente.display_name}**!",
            color=discord.Color.green()
        )
        confirm_embed.add_field(name="🆔 ID", value=f"`{anon_id}`", inline=True)

        temp_msg = await ctx.send(embed=confirm_embed)
        await asyncio.sleep(15)
        try:
            await temp_msg.delete()
        except:
            pass

    except discord.Forbidden:
        # L'utente ha i DM chiusi
        error_embed = discord.Embed(
            title="❌ Invio Fallito",
            description=f"Non riesco a inviare il messaggio a **{utente.display_name}** perché ha i DM chiusi!",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=error_embed)
        await asyncio.sleep(15)
        try:
            await temp_msg.delete()
        except:
            pass


@bot.command(name='anonimo_risposta', aliases=['anon_reply'])
async def anonymous_reply(ctx, anon_id: str, *, risposta=None):
    """Risponde a un messaggio anonimo (solo per chi l'ha ricevuto)
    Uso: !anonimo_risposta <ID> <risposta>"""

    # Elimina subito il comando per privacy
    try:
        await ctx.message.delete()
    except:
        pass

    if not risposta:
        embed = discord.Embed(
            title="❌ Risposta Vuota",
            description="Devi specificare una risposta!\n**Uso:** `!anonimo_risposta <ID> <risposta>`",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    # Pulisci l'ID
    anon_id = anon_id.replace('`', '').strip()

    # Carica i dati anonimi
    anonymous_data = load_anonymous_data()

    if anon_id not in anonymous_data:
        embed = discord.Embed(
            title="❌ ID Non Trovato",
            description="L'ID del messaggio anonimo non è valido o non esiste!",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    original_msg = anonymous_data[anon_id]

    # Verifica che sia un DM e che l'utente sia il destinatario
    if original_msg.get('type') != 'dm' or original_msg.get('target_user_id') != ctx.author.id:
        embed = discord.Embed(
            title="🚫 Non Autorizzato",
            description="Puoi rispondere solo ai messaggi anonimi che hai ricevuto in DM!",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    # Controlla cooldown
    in_cooldown, time_left = check_anonymous_cooldown(ctx.author.id)
    if in_cooldown:
        minutes = time_left // 60
        seconds = time_left % 60
        embed = discord.Embed(
            title="⏰ Cooldown Attivo",
            description=f"Devi aspettare ancora **{minutes}m {seconds}s** prima di inviare un'altra risposta!",
            color=discord.Color.orange()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return

    # Genera nuovo ID per la risposta
    reply_id = generate_anonymous_id()

    # Salva la risposta
    anonymous_data[reply_id] = {
        'user_id': ctx.author.id,
        'username': ctx.author.name,
        'display_name': ctx.author.display_name,
        'original_sender_id': original_msg['user_id'],
        'guild_id': ctx.guild.id,
        'message': risposta,
        'timestamp': datetime.utcnow().isoformat(),
        'type': 'reply',
        'reply_to': anon_id,
        'user_hash': hash_user_id(ctx.author.id)
    }
    save_anonymous_data(anonymous_data)

    # Imposta cooldown
    set_anonymous_cooldown(ctx.author.id)

    # Invia la risposta al mittente originale
    try:
        original_sender = bot.get_user(original_msg['user_id'])
        if original_sender:
            reply_embed = discord.Embed(
                title="💬 Risposta al Tuo Messaggio Anonimo",
                description=risposta,
                color=discord.Color.blue(),
                timestamp=datetime.utcnow()
            )

            reply_embed.add_field(
                name="📩 In Risposta a",
                value=f"Messaggio ID: `{anon_id}`",
                inline=True
            )

            reply_embed.add_field(
                name="🆔 ID Risposta",
                value=f"`{reply_id}`",
                inline=True
            )

            reply_embed.add_field(
                name="📨 Server",
                value=ctx.guild.name,
                inline=True
            )

            reply_embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/735395698315059210.png")
            reply_embed.set_footer(text=f"Sistema Risposte Anonime • ID: {reply_id}")

            await original_sender.send(embed=reply_embed)

            # Conferma al mittente della risposta
            confirm_embed = discord.Embed(
                title="✅ Risposta Inviata",
                description="La tua risposta è stata inviata al mittente originale!",
                color=discord.Color.green()
            )
            temp_msg = await ctx.send(embed=confirm_embed)
            await asyncio.sleep(15)
            try:
                await temp_msg.delete()
            except:
                pass

    except Exception as e:
        error_embed = discord.Embed(
            title="❌ Errore Invio",
            description="Non riesco a inviare la risposta al mittente originale!",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=error_embed)
        await asyncio.sleep(15)
        try:
            await temp_msg.delete()
        except:
            pass


# ========== COMANDI ADMIN ANONIMO ==========

@bot.command(name='anonimo_info')
@commands.has_permissions(administrator=True)
async def anonymous_info(ctx, anon_id: str):
    """Mostra informazioni su un messaggio anonimo (solo admin)"""

    # Pulisci l'ID
    anon_id = anon_id.replace('`', '').strip()

    # Verifica ruolo admin se configurato
    if ANONYMOUS_ADMIN_ROLE_ID:
        admin_role = ctx.guild.get_role(ANONYMOUS_ADMIN_ROLE_ID)
        if admin_role and admin_role not in ctx.author.roles:
            embed = discord.Embed(
                title="🚫 Accesso Negato",
                description="Solo gli amministratori possono usare questo comando!",
                color=discord.Color.red()
            )
            await ctx.send(embed=embed)
            return

    # Carica i dati
    anonymous_data = load_anonymous_data()

    if anon_id not in anonymous_data:
        embed = discord.Embed(
            title="❌ ID Non Trovato",
            description="L'ID del messaggio anonimo non è valido o non esiste!",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    msg_data = anonymous_data[anon_id]

    embed = discord.Embed(
        title="🔍 Informazioni Messaggio Anonimo",
        color=discord.Color.blue()
    )

    embed.add_field(name="🆔 ID Messaggio", value=f"`{anon_id}`", inline=True)
    embed.add_field(name="👤 Utente", value=f"<@{msg_data['user_id']}>", inline=True)
    embed.add_field(name="📝 Username", value=msg_data['username'], inline=True)
    embed.add_field(name="🏷️ Display Name", value=msg_data['display_name'], inline=True)
    embed.add_field(name="📅 Data/Ora", value=f"<t:{int(datetime.fromisoformat(msg_data['timestamp']).timestamp())}:F>",
                    inline=True)
    embed.add_field(name="📍 Canale", value=f"<#{msg_data['channel_id']}>", inline=True)

    if msg_data.get('type') == 'dm':
        embed.add_field(name="📨 Tipo", value="DM Anonimo", inline=True)
        embed.add_field(name="🎯 Destinatario", value=f"<@{msg_data['target_user_id']}>", inline=True)
    elif msg_data.get('type') == 'reply':
        embed.add_field(name="📨 Tipo", value="Risposta Anonima", inline=True)
        embed.add_field(name="↩️ In Risposta a", value=f"`{msg_data['reply_to']}`", inline=True)
    else:
        embed.add_field(name="📨 Tipo", value="Messaggio Pubblico", inline=True)

    embed.add_field(name="💬 Messaggio", value=msg_data['message'], inline=False)
    embed.add_field(name="🔐 Hash Utente", value=f"`{msg_data['user_hash']}`", inline=True)

    embed.set_footer(text=f"Richiesto da {ctx.author.display_name}")

    await ctx.send(embed=embed)


@bot.command(name='anonimo_ban')
@commands.has_permissions(administrator=True)
async def anonymous_ban(ctx, utente: discord.Member, *, motivo=None):
    """Impedisce a un utente di usare messaggi anonimi"""

    # Carica i dati di ban
    anonymous_data = load_anonymous_data()
    if 'banned_users' not in anonymous_data:
        anonymous_data['banned_users'] = {}

    anonymous_data['banned_users'][str(utente.id)] = {
        'banned_by': ctx.author.id,
        'banned_at': datetime.utcnow().isoformat(),
        'reason': motivo or "Non specificato"
    }
    save_anonymous_data(anonymous_data)

    embed = discord.Embed(
        title="🚫 Utente Bannato dall'Anonimo",
        description=f"**{utente.display_name}** non può più usare messaggi anonimi",
        color=discord.Color.red()
    )
    embed.add_field(name="👤 Utente", value=utente.mention, inline=True)
    embed.add_field(name="👨‍💼 Bannato da", value=ctx.author.mention, inline=True)
    embed.add_field(name="📝 Motivo", value=motivo or "Non specificato", inline=False)

    await ctx.send(embed=embed)


@bot.command(name='anonimo_stats')
@commands.has_permissions(administrator=True)
async def anonymous_stats(ctx):
    """Mostra statistiche sui messaggi anonimi"""

    anonymous_data = load_anonymous_data()

    # Filtra solo i messaggi (non i ban)
    messages = {k: v for k, v in anonymous_data.items() if k != 'banned_users' and isinstance(v, dict)}

    total_messages = len(messages)
    dm_messages = len([m for m in messages.values() if m.get('type') == 'dm'])
    public_messages = len([m for m in messages.values() if m.get('type') != 'dm' and m.get('type') != 'reply'])
    replies = len([m for m in messages.values() if m.get('type') == 'reply'])

    # Utenti unici
    unique_users = len(set(m['user_id'] for m in messages.values()))

    # Utenti bannati
    banned_count = len(anonymous_data.get('banned_users', {}))

    embed = discord.Embed(
        title="📊 Statistiche Sistema Anonimo",
        color=discord.Color.blue()
    )

    embed.add_field(name="📨 Messaggi Totali", value=total_messages, inline=True)
    embed.add_field(name="👥 Messaggi Pubblici", value=public_messages, inline=True)
    embed.add_field(name="💌 DM Anonimi", value=dm_messages, inline=True)
    embed.add_field(name="💬 Risposte", value=replies, inline=True)
    embed.add_field(name="👤 Utenti Unici", value=unique_users, inline=True)
    embed.add_field(name="🚫 Utenti Bannati", value=banned_count, inline=True)

    # Messaggi per ora nelle ultime 24h
    now = datetime.utcnow()
    last_24h = [m for m in messages.values()
                if datetime.fromisoformat(m['timestamp']) > now - timedelta(hours=24)]

    embed.add_field(name="📈 Ultime 24h", value=len(last_24h), inline=True)

    embed.set_footer(text=f"Generato da {ctx.author.display_name}")

    await ctx.send(embed=embed)


# ========== HELP ANONIMO ==========

@bot.command(name='help_anonimo')
async def help_anonymous(ctx):
    """Guida al sistema messaggi anonimi"""

    embed = discord.Embed(
        title="👤 Guida Sistema Messaggi Anonimi",
        description="Come usare i messaggi anonimi nel server",
        color=discord.Color.purple()
    )

    embed.add_field(
        name="💬 Comandi Utente",
        value="• `!anonimo <messaggio>` - Invia messaggio anonimo pubblico\n• `!anonimo_dm @utente <messaggio>` - Invia DM anonimo\n• `!anonimo_risposta <ID> <risposta>` - Rispondi a DM anonimo",
        inline=False
    )

    embed.add_field(
        name="👑 Comandi Admin",
        value="• `!anonimo_info <ID>` - Info su messaggio anonimo\n• `!anonimo_ban @utente [motivo]` - Banna dall'anonimo\n• `!anonimo_stats` - Statistiche sistema",
        inline=False
    )

    embed.add_field(
        name="⏰ Cooldown",
        value=f"Puoi inviare un messaggio anonimo ogni **{ANONYMOUS_COOLDOWN // 60} minuti**",
        inline=False
    )

    embed.add_field(
        name="🔒 Privacy e Sicurezza",
        value="• La tua identità è protetta dagli altri utenti\n• Gli admin possono vedere chi scrive per moderazione\n• I DM anonimi sono tracciabili per sicurezza\n• Usa responsabilmente questo sistema",
        inline=False
    )

    embed.add_field(
        name="📝 Regole",
        value="• Non usare per molestie o spam\n• Rispetta le regole del server\n• Contenuti inappropriati = ban dall'anonimo\n• Massimo 1500 caratteri per messaggio",
        inline=False
    )

    embed.add_field(
        name="💡 Consigli",
        value="• Salva l'ID del messaggio per riferimento\n• Puoi rispondere ai DM anonimi ricevuti\n• Il sistema registra tutto per la moderazione\n• Usa con rispetto e responsabilità",
        inline=False
    )

    embed.set_footer(text="Sistema sviluppato per la community")

    await ctx.send(embed=embed)


# ========== MODIFICA COMANDO ANONIMO PER CONTROLLO BAN ==========

# Aggiungi questa funzione di controllo ban prima dei comandi
def check_anonymous_ban(user_id):
    """Controlla se l'utente è bannato dall'anonimo"""
    anonymous_data = load_anonymous_data()
    banned_users = anonymous_data.get('banned_users', {})
    return str(user_id) in banned_users


# Modifica i comandi anonimo per includere questo controllo
# (aggiungi queste righe all'inizio di ogni comando anonimo)

# All'inizio di anonymous_message, anonymous_dm, anonymous_reply:
"""
    # Controlla se l'utente è bannato
    if check_anonymous_ban(ctx.author.id):
        embed = discord.Embed(
            title="🚫 Accesso Negato",
            description="Sei stato bannato dall'uso dei messaggi anonimi!",
            color=discord.Color.red()
        )
        temp_msg = await ctx.send(embed=embed)
        await asyncio.sleep(10)
        try:
            await temp_msg.delete()
        except:
            pass
        return
"""
# ===== SISTEMA NASCONDERE OGGETTI - VERSIONE MANUALE =====
# Database per oggetti nascosti
hidden_items_db = {}


# ===== COMANDI PRINCIPALI =====

@bot.command(name='nascondi')
async def hide_item_manual(ctx, item_name, quantity: int = 1):
    """Nasconde un oggetto - CON FOTO OBBLIGATORIA"""
    user_id = ctx.author.id

    # Crea l'embed con istruzioni per la foto
    embed = discord.Embed(
        title="📸 Foto Richiesta per Nascondere",
        description=f"Per nascondere **{quantity}x {item_name}** devi inviare una foto!",
        color=0xFFFF00
    )

    embed.add_field(
        name="📋 Istruzioni:",
        value=f"1️⃣ Scatta una **foto** che mostri dove hai nascosto l'oggetto\n\n2️⃣ **Invia la foto** in questo canale come messaggio\n\n3️⃣ La foto servirà come **prova** per recuperare l'oggetto",
        inline=False
    )

    embed.add_field(
        name="⚠️ Importante:",
        value="• La foto deve mostrare chiaramente il luogo\n• Senza foto, non potrai nascondere l'oggetto\n• La stessa foto ti servirà per recuperarlo",
        inline=False
    )

    embed.set_footer(text="Invia una foto adesso per continuare (hai 5 minuti)")

    await ctx.send(embed=embed)

    # Attende la foto
    def check_photo(message):
        return (message.author == ctx.author and
                message.channel == ctx.channel and
                len(message.attachments) > 0 and
                any(attachment.filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp'))
                    for attachment in message.attachments))

    try:
        photo_msg = await bot.wait_for('message', check=check_photo, timeout=300.0)  # 5 minuti
    except asyncio.TimeoutError:
        timeout_embed = discord.Embed(
            title="⏰ Timeout",
            description="Non hai inviato una foto in tempo. Operazione annullata.",
            color=0x808080
        )
        await ctx.send(embed=timeout_embed)
        return

    # Salva nel database con URL della foto
    if user_id not in hidden_items_db:
        hidden_items_db[user_id] = []

    photo_url = photo_msg.attachments[0].url

    hidden_items_db[user_id].append({
        'name': item_name,
        'quantity': quantity,
        'hidden_at': datetime.now().isoformat(),
        'original_user': ctx.author.name,
        'photo_url': photo_url,
        'photo_message_id': photo_msg.id
    })

    # Conferma finale con foto
    success_embed = discord.Embed(
        title="🕳️ Oggetto Nascosto con Foto!",
        description=f"**{quantity}x {item_name}** è stato nascosto con successo!",
        color=0x00FF00
    )

    success_embed.add_field(
        name="📦 Dettagli:",
        value=f"**Oggetto:** {item_name}\n**Quantità:** {quantity}\n**Nascosto da:** {ctx.author.mention}\n**Foto salvata:** ✅",
        inline=True
    )

    success_embed.add_field(
        name="🔓 Per recuperare:",
        value=f"`!recupera {item_name} {quantity}`\n*(dovrai inviare la stessa foto)*",
        inline=True
    )

    success_embed.set_image(url=photo_url)
    success_embed.set_footer(text="Foto del nascondiglio salvata nel sistema!")

    await ctx.send(embed=success_embed)


@bot.command(name='recupera')
async def unhide_item_manual(ctx, item_name, quantity: int = 1):
    """Recupera un oggetto nascosto - CON FOTO OBBLIGATORIA"""
    user_id = ctx.author.id

    if user_id not in hidden_items_db:
        embed = discord.Embed(
            title="❌ Nessun Oggetto Nascosto",
            description="Non hai oggetti nascosti!",
            color=0xFF0000
        )
        await ctx.send(embed=embed)
        return

    # Trova l'oggetto
    item_found = None
    item_index = None

    for i, hidden_item in enumerate(hidden_items_db[user_id]):
        if hidden_item['name'].lower() == item_name.lower():
            if hidden_item['quantity'] >= quantity:
                item_found = hidden_item
                item_index = i
                break

    if not item_found:
        embed = discord.Embed(
            title="❌ Oggetto Non Trovato",
            description=f"Non hai **{item_name}** tra gli oggetti nascosti o quantità insufficiente!",
            color=0xFF0000
        )
        embed.add_field(
            name="💡 Suggerimento:",
            value="Usa `!nascosti` per vedere tutti i tuoi oggetti nascosti",
            inline=False
        )
        await ctx.send(embed=embed)
        return

    # Mostra la foto originale e chiede conferma
    confirm_embed = discord.Embed(
        title="📸 Foto Richiesta per Recuperare",
        description=f"Per recuperare **{quantity}x {item_name}** devi inviare la stessa foto!",
        color=0x00FF00
    )

    confirm_embed.add_field(
        name="📋 Istruzioni:",
        value=f"1️⃣ Guarda la **foto originale** qui sotto\n\n2️⃣ **Scatta e invia** una foto dello stesso luogo\n\n3️⃣ La foto deve corrispondere per recuperare l'oggetto",
        inline=False
    )

    confirm_embed.add_field(
        name="ℹ️ Info Oggetto:",
        value=f"**Nascosto il:** {item_found['hidden_at'][:10]}\n**Quantità disponibile:** {item_found['quantity']}",
        inline=False
    )

    confirm_embed.set_image(url=item_found['photo_url'])
    confirm_embed.set_footer(text="Invia una foto dello stesso luogo (hai 5 minuti)")

    await ctx.send(embed=confirm_embed)

    # Attende la foto di conferma
    def check_photo(message):
        return (message.author == ctx.author and
                message.channel == ctx.channel and
                len(message.attachments) > 0 and
                any(attachment.filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp'))
                    for attachment in message.attachments))

    try:
        confirmation_photo = await bot.wait_for('message', check=check_photo, timeout=300.0)
    except asyncio.TimeoutError:
        timeout_embed = discord.Embed(
            title="⏰ Timeout",
            description="Non hai inviato la foto di conferma in tempo. Operazione annullata.",
            color=0x808080
        )
        await ctx.send(embed=timeout_embed)
        return

    # Aggiorna database
    if item_found['quantity'] == quantity:
        hidden_items_db[user_id].pop(item_index)
    else:
        hidden_items_db[user_id][item_index]['quantity'] -= quantity

    if not hidden_items_db[user_id]:
        del hidden_items_db[user_id]

    # Conferma successo con entrambe le foto
    success_embed = discord.Embed(
        title="📦 Oggetto Recuperato con Foto!",
        description=f"**{quantity}x {item_name}** è stato recuperato con successo!",
        color=0x00FF00
    )

    success_embed.add_field(
        name="✅ Completato:",
        value=f"Foto di conferma accettata!\nL'oggetto è ora disponibile per l'uso normale!",
        inline=False
    )

    success_embed.add_field(
        name="📸 Foto Originale:",
        value="La foto del nascondiglio originale",
        inline=True
    )

    success_embed.add_field(
        name="📸 Foto Conferma:",
        value="La tua foto di conferma",
        inline=True
    )

    success_embed.set_image(url=confirmation_photo.attachments[0].url)
    success_embed.set_thumbnail(url=item_found['photo_url'])

    await ctx.send(embed=success_embed)


@bot.command(name='nascosti')
async def list_hidden_items(ctx):
    """Mostra gli oggetti nascosti dell'utente"""
    user_id = ctx.author.id

    if user_id not in hidden_items_db or not hidden_items_db[user_id]:
        embed = discord.Embed(
            title="📭 Nessun Oggetto Nascosto",
            description="Non hai oggetti nascosti al momento!",
            color=0x808080
        )
        embed.add_field(
            name="💡 Come nascondere oggetti:",
            value="Usa `!nascondi <nome_oggetto> [quantità]`",
            inline=False
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title="🕳️ I Tuoi Oggetti Nascosti",
        description=f"Hai **{len(hidden_items_db[user_id])}** tipi di oggetti nascosti:",
        color=0x2F3136
    )

    total_items = 0
    for i, item in enumerate(hidden_items_db[user_id]):
        total_items += item['quantity']

        embed.add_field(
            name=f"📦 {item['name']}",
            value=f"**Quantità:** {item['quantity']}\n**Nascosto:** {item['hidden_at'][:10]}\n**Foto:** [Vedi nascondiglio]({item['photo_url']})\n**Recupera:** `!recupera {item['name']} {item['quantity']}`",
            inline=True
        )

        # Massimo 25 campi per embed
        if i >= 24:
            embed.add_field(
                name="➕ Altri oggetti...",
                value=f"E altri {len(hidden_items_db[user_id]) - 25} oggetti",
                inline=False
            )
            break

    embed.add_field(
        name="📊 Statistiche:",
        value=f"**Totale oggetti:** {total_items}\n**Tipi diversi:** {len(hidden_items_db[user_id])}",
        inline=False
    )

    embed.set_footer(text="Gli oggetti nascosti sono al sicuro e solo tu puoi recuperarli!")
    await ctx.send(embed=embed)


@bot.command(name='backup_nascosti')
@commands.has_permissions(administrator=True)
async def backup_hidden(ctx):
    """Salva backup degli oggetti nascosti"""
    if not hidden_items_db:
        await ctx.send("📭 Nessun dato da salvare!")
        return

    # Crea statistiche
    total_users = len(hidden_items_db)
    total_items = sum(len(items) for items in hidden_items_db.values())

    embed = discord.Embed(
        title="💾 Backup Oggetti Nascosti",
        description="Backup completato con successo!",
        color=0x00FF00
    )
    embed.add_field(
        name="📊 Statistiche:",
        value=f"**Utenti:** {total_users}\n**Oggetti totali:** {total_items}",
        inline=True
    )

    # Salva file
    backup_data = {
        "backup_date": datetime.now().isoformat(),
        "stats": {"users": total_users, "items": total_items},
        "data": hidden_items_db
    }

    with open('hidden_items_backup.json', 'w', encoding='utf-8') as f:
        json.dump(backup_data, f, indent=2, ensure_ascii=False)

    await ctx.send(embed=embed, file=discord.File('hidden_items_backup.json'))


# ===== FINE SISTEMA =====

WARNS_FILE = "warns.json"

# ID dei ruoli di sanzione in ordine progressivo
SANCTION_ROLE_IDS = [
    1250240442600259649, # Warn 1
    1250240443594309734, # Warn 2
    1250240444671987765,  # Warn 3
    1250240445855043675,  # Ban 12h
    1250240447050289244,  # Ban 24h
    1250240448728141824,  # Ban 48h
    1250240449671729215  # Ban 72h
]


def load_warns():
    if os.path.exists(WARNS_FILE):
        with open(WARNS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_warns(warns_data):
    with open(WARNS_FILE, 'w', encoding='utf-8') as f:
        json.dump(warns_data, f, indent=4, ensure_ascii=False)


def get_next_sanction_role(guild, current_warns):
    if current_warns < len(SANCTION_ROLE_IDS):
        role_id = SANCTION_ROLE_IDS[current_warns]
        return guild.get_role(role_id)
    return None


async def remove_previous_sanction_roles(member):
    roles_to_remove = []
    for role in member.roles:
        if role.id in SANCTION_ROLE_IDS:
            roles_to_remove.append(role)
    if roles_to_remove:
        await member.remove_roles(*roles_to_remove, reason="Aggiornamento sanzione")


@bot.command(name="warn")
@commands.has_permissions(kick_members=True)
async def warn_user(ctx, member: discord.Member, quantita_warn: int, numero_assistenza: str, *,
                    motivo: str = "Nessun motivo specificato"):
    """Comando per warnare un utente - Uso: !warn @utente 2 123 motivo del warn"""

    # Controlli
    if quantita_warn < 1 or quantita_warn > len(SANCTION_ROLE_IDS):
        await ctx.send(f"❌ La quantità di warn deve essere tra 1 e {len(SANCTION_ROLE_IDS)}!")
        return

    if not numero_assistenza.isdigit() or len(numero_assistenza) != 3:
        await ctx.send("❌ Il numero assistenza deve essere di esattamente 3 cifre!")
        return

    # Carica dati
    warns_data = load_warns()
    user_id = str(member.id)

    if user_id not in warns_data:
        warns_data[user_id] = []

    current_warns = len(warns_data[user_id])

    # Aggiungi warn
    for i in range(quantita_warn):
        warn_data = {
            "id_discord": member.id,
            "motivo": motivo,
            "staff": ctx.author.id,
            "numero_assistenza": numero_assistenza,
            "data": datetime.now().isoformat(),
            "warn_number": current_warns + i + 1
        }
        warns_data[user_id].append(warn_data)

    new_total_warns = current_warns + quantita_warn

    # Determina sanzione
    if new_total_warns <= len(SANCTION_ROLE_IDS):
        final_role = get_next_sanction_role(ctx.guild, new_total_warns - 1)
        if final_role:
            sanzione = f"<@&{final_role.id}>"
        else:
            sanzione = "❌ Ruolo non trovato nel server"
    else:
        sanzione = "Valutazione manuale richiesta (Limite superato)"
        final_role = None

    # Applica ruolo
    if final_role:
        await remove_previous_sanction_roles(member)
        await member.add_roles(final_role, reason=f"Warn +{quantita_warn} (Totale: {new_total_warns}): {motivo}")

    save_warns(warns_data)

    # Crea embed
    embed = discord.Embed(title="🚨 MODULO WARN", color=0xFF0000, timestamp=datetime.now())
    embed.add_field(name="• ID DISCORD:", value=f"`{member.id}`", inline=False)
    embed.add_field(name="• Motivo:", value=f"`{motivo}`", inline=False)
    embed.add_field(name="• Sanzione:", value=sanzione, inline=False)
    embed.add_field(name="• Assistenza effettuata da:", value=f"`{ctx.author.display_name} ({ctx.author.id})`",
                    inline=False)
    embed.add_field(name="• Numero Assistenza (3 Cifre della richiesta):", value=f"`{numero_assistenza}`", inline=False)
    embed.add_field(name="• Prove (clip o screen):", value="`Allega qui le prove`", inline=False)

    warn_text = f"Warn +{quantita_warn} (Totale: {new_total_warns})" if quantita_warn > 1 else f"Warn #{new_total_warns}"
    embed.set_footer(text=f"{warn_text} | {member.display_name}")
    embed.set_thumbnail(url=member.display_avatar.url)

    # Invia messaggio
    separator = "------------------------------------"
    message_content = f"{sanzione}\n{separator}" if final_role else separator
    await ctx.send(message_content, embed=embed)

    # Conferma staff
    warn_msg = f"warn" if quantita_warn == 1 else f"{quantita_warn} warn"
    sanzione_nome = final_role.name if final_role else "Valutazione manuale"
    await ctx.author.send(f"✅ {warn_msg.capitalize()} assegnato con successo a {member.mention}!\n"
                          f"Sanzione applicata: **{sanzione_nome}**\nTotale warn: **{new_total_warns}**")


@bot.command(name="warns")
async def check_warns(ctx, member: discord.Member = None):
    """Controlla i warn di un utente"""
    if member is None:
        member = ctx.author

    warns_data = load_warns()
    user_id = str(member.id)
    warns = warns_data.get(user_id, [])

    if not warns:
        await ctx.send(f"✅ {member.display_name} non ha warn.")
        return

    embed = discord.Embed(title=f"📋 Warn di {member.display_name}", color=0xFFAA00, timestamp=datetime.now())

    for i, warn in enumerate(warns, 1):
        staff_user = bot.get_user(warn['staff'])
        staff_name = staff_user.display_name if staff_user else "Staff Sconosciuto"

        embed.add_field(
            name=f"Warn #{i}",
            value=f"**Motivo:** {warn['motivo']}\n**Staff:** {staff_name}\n**N° Assistenza:** {warn['numero_assistenza']}\n**Data:** {warn['data'][:10]}",
            inline=False
        )

    embed.set_thumbnail(url=member.display_avatar.url)
    embed.set_footer(text=f"Totale warn: {len(warns)}")
    await ctx.send(embed=embed)


# Comando debug per verificare i ruoli
@bot.command(name="debug_warn")
async def debug_warn_roles(ctx):
    """Debug per verificare i ruoli di sanzione"""
    embed = discord.Embed(title="🔍 Debug Ruoli Sanzione", color=0x00FF00)

    found_roles = []
    missing_roles = []

    for i, role_id in enumerate(SANCTION_ROLE_IDS):
        role = ctx.guild.get_role(role_id)
        if role:
            found_roles.append(f"{i + 1}. {role.name} (ID: {role_id})")
        else:
            missing_roles.append(f"{i + 1}. ID: {role_id} ❌ NON TROVATO")

    if found_roles:
        embed.add_field(name="✅ Ruoli Trovati:", value="\n".join(found_roles), inline=False)

    if missing_roles:
        embed.add_field(name="❌ Ruoli Mancanti:", value="\n".join(missing_roles), inline=False)

    await ctx.send(embed=embed)

#=================Nascondi oggeti==================

# ========== COMANDO ANNUNCIO MIGLIORATO ==========
# Da aggiungere al main.py

@bot.command(name='annuncio')
@commands.has_permissions(administrator=True)
async def annuncio(ctx, titolo: str, *, descrizione: str):
    """Crea un annuncio con titolo e descrizione personalizzati"""

    # ID del ruolo da taggare (sostituisci con l'ID del tuo ruolo)
    RUOLO_ID = 1398724274155687947  # ⬅️ INSERISCI QUI L'ID DEL RUOLO

    # Crea l'embed migliorato
    embed = discord.Embed(
        title=f"📢 {titolo}",
        description=descrizione,
        color=0x00ff88,  # Verde acceso
        timestamp=datetime.utcnow()
    )

    # Aggiungi il footer con chi ha fatto l'annuncio
    embed.set_footer(
        text=f"Annuncio creato da {ctx.author.display_name}",
        icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url
    )

    # Aggiungi una thumbnail (icona del server)
    if ctx.guild.icon:
        embed.set_thumbnail(url=ctx.guild.icon.url)

    # Aggiungi un campo decorativo
    embed.add_field(
        name="📅 Data",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=True
    )

    embed.add_field(
        name="👤 Autore",
        value=f"{ctx.author.mention}",
        inline=True
    )

    # Separatore visivo
    embed.add_field(name="━━━━━━━━━━━━━━━━━━", value="", inline=False)

    # Ottieni il ruolo da taggare
    ruolo = ctx.guild.get_role(RUOLO_ID)

    # Crea il messaggio con il tag del ruolo
    if ruolo:
        messaggio = f"{ruolo.mention} 🔔"
    else:
        messaggio = "🔔 **Nuovo Annuncio!**"

    # Invia l'annuncio
    await ctx.send(content=messaggio, embed=embed)

    # Elimina il comando originale
    await ctx.message.delete()


# ========== VERSIONE ALTERNATIVA CON PIÙ PERSONALIZZAZIONI ==========
@bot.command(name='annuncio_pro')
@commands.has_permissions(administrator=True)
async def annuncio_pro(ctx, titolo: str, colore: str = "verde", *, descrizione: str):
    """Versione avanzata con colori personalizzabili

    Colori disponibili: rosso, verde, blu, giallo, viola, arancione, rosa
    Uso: !annuncio_pro "Titolo" colore "Descrizione"
    """

    # ID del ruolo da taggare
    RUOLO_ID = 1398724274155687947  # ⬅️ INSERISCI QUI L'ID DEL RUOLO

    # Dizionario colori
    colori = {
        "rosso": 0xff0000,
        "verde": 0x00ff88,
        "blu": 0x0099ff,
        "giallo": 0xffff00,
        "viola": 0x9932cc,
        "arancione": 0xff8c00,
        "rosa": 0xff69b4,
        "oro": 0xffd700,
        "argento": 0xc0c0c0
    }

    # Emoji per ogni colore
    emoji_colori = {
        "rosso": "🔴",
        "verde": "🟢",
        "blu": "🔵",
        "giallo": "🟡",
        "viola": "🟣",
        "arancione": "🟠",
        "rosa": "🩷",
        "oro": "🌟",
        "argento": "⭐"
    }

    # Seleziona colore e emoji
    colore_hex = colori.get(colore.lower(), 0x00ff88)
    emoji = emoji_colori.get(colore.lower(), "📢")

    # Crea l'embed super carino
    embed = discord.Embed(
        title=f"{emoji} {titolo} {emoji}",
        description=f"```\n{descrizione}\n```",
        color=colore_hex,
        timestamp=datetime.utcnow()
    )

    # Banner decorativo
    embed.add_field(
        name="✨ ════════════════════════ ✨",
        value="",
        inline=False
    )

    # Informazioni dettagliate
    embed.add_field(
        name="📅 Pubblicato il",
        value=f"<t:{int(datetime.utcnow().timestamp())}:F>",
        inline=True
    )

    embed.add_field(
        name="👑 Creato da",
        value=f"{ctx.author.mention}",
        inline=True
    )

    embed.add_field(
        name="🎨 Colore",
        value=f"{emoji} {colore.title()}",
        inline=True
    )

    # Footer elegante
    embed.set_footer(
        text=f"📋 Annunci del server {ctx.guild.name} • ID: {ctx.message.id}",
        icon_url=ctx.guild.icon.url if ctx.guild.icon else None
    )

    # Immagine del profilo dell'autore
    embed.set_author(
        name=f"Annuncio di {ctx.author.display_name}",
        icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url
    )

    # Thumbnail del server
    if ctx.guild.icon:
        embed.set_thumbnail(url=ctx.guild.icon.url)

    # Tag del ruolo
    ruolo = ctx.guild.get_role(RUOLO_ID)

    if ruolo:
        messaggio = f"🔔 {ruolo.mention} **Nuovo annuncio importante!** 🔔"
    else:
        messaggio = "🔔 **Nuovo Annuncio Importante!** 🔔"

    # Invia con reazioni automatiche
    msg = await ctx.send(content=messaggio, embed=embed)

    # Aggiungi reazioni
    await msg.add_reaction("👍")
    await msg.add_reaction("❤️")
    await msg.add_reaction("🔥")

    # Elimina il comando originale
    await ctx.message.delete()


# Gestione errori migliorata
@annuncio.error
@annuncio_pro.error
async def annuncio_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Permessi Insufficienti",
            description="Solo gli amministratori possono creare annunci!",
            color=0xff0000
        )
        await ctx.send(embed=embed, delete_after=5)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="❌ Parametri Mancanti",
            description="**Uso corretto:**\n`!annuncio \"Titolo\" Descrizione`\n`!annuncio_pro \"Titolo\" colore Descrizione`",
            color=0xff8c00
        )
        await ctx.send(embed=embed, delete_after=10)
    else:
        embed = discord.Embed(
            title="❌ Errore",
            description=f"Si è verificato un errore: `{error}`",
            color=0xff0000
        )
        await ctx.send(embed=embed, delete_after=5)

# Aggiungi queste righe al sistema di inizializzazione esistente:





if __name__ == "__main__":
    if not token:
        print("❌ ERRORE: Token Discord non trovato!")
        print("Assicurati di avere un file .env con DISCORD_TOKEN=il_tuo_token")
    else:
        try:
            # Inizializza tutti i sistemi
            initialize_distribution_system()
            initialize_supplier_system()
            initialize_weapon_supplier_system()
            initialize_robbery_system()
            initialize_smuggling_system()

            # Aggiungi questa riga

            # Log dei sistemi caricati
            print("🔄 Caricamento sistemi...")
            print("✅ Sistema distribuzione droga caricato!")
            print("✅ Sistema furto veicoli caricato!")
            print("✅ Sistema laboratori caricato!")
            print("✅ Sistema fornitori internazionali caricato!")
            print("✅ Sistema fornitori armi caricato!")
            print("✅ Sistema rapine caricato!")
            print("✅ Sistema contrabbando caricato!")
            # Aggiungi questa riga

            print("\n🚀 Avvio bot...")
            bot.run(token)
        except discord.LoginFailure:
            print("❌ ERRORE: Token Discord non valido!")
        except Exception as e:
            print(f"❌ ERRORE nell'avvio del bot: {e}")

