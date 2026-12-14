"""Synthetic industrial catalog and customer data for local development."""


CATEGORIES = [
    ("PRESSURE", "Pressure Sensors"),
    ("TEMPERATURE", "Temperature Sensors"),
    ("PROXIMITY", "Proximity Sensors"),
    ("MOTORS", "Electric Motors"),
    ("DRIVES", "Frequency Converters"),
    ("VALVES", "Industrial Valves"),
    ("BEARINGS", "Industrial Bearings"),
    ("PUMPS", "Hydraulic Pumps"),
    ("ELECTRICAL", "Electrical Components"),
    ("AUTOMATION", "Automation Systems"),
]


# SKU, category, name, price in cents, physical stock, reserved stock,
# Finnish singular, Finnish inflected form, English singular, English plural.

PRODUCTS = [
    (
        "PS-100", "PRESSURE", "Pressure Sensor 0-10 bar",
        8990, 50, 2,
        "paineanturi", "paineanturia",
        "pressure sensor", "pressure sensors",
    ),
    (
        "PS-200", "PRESSURE", "Pressure Sensor 0-25 bar",
        11990, 15, 3,
        "paineanturi", "paineanturia",
        "pressure sensor", "pressure sensors",
    ),
    (
        "PS-300", "PRESSURE", "Pressure Sensor 0-100 bar",
        18900, 5, 0,
        "paineanturi", "paineanturia",
        "pressure sensor", "pressure sensors",
    ),
    (
        "TS-100", "TEMPERATURE", "Temperature Sensor PT100",
        6500, 40, 8,
        "lämpötila-anturi", "lämpötila-anturista",
        "temperature sensor", "temperature sensors",
    ),
    (
        "TS-200", "TEMPERATURE", "Temperature Sensor PT1000",
        7900, 20, 2,
        "lämpötila-anturi", "lämpötila-anturista",
        "temperature sensor", "temperature sensors",
    ),
    (
        "TS-300", "TEMPERATURE", "Temperature Transmitter",
        14900, 7, 0,
        "lämpötilalähetin", "lämpötilalähetintä",
        "temperature transmitter", "temperature transmitters",
    ),
    (
        "PR-100", "PROXIMITY", "Inductive Proximity Sensor M12",
        3990, 70, 5,
        "lähestymisanturi", "lähestymisanturia",
        "proximity sensor", "proximity sensors",
    ),
    (
        "PR-200", "PROXIMITY", "Inductive Proximity Sensor M18",
        4990, 40, 5,
        "lähestymisanturi", "lähestymisanturia",
        "proximity sensor", "proximity sensors",
    ),
    (
        "PR-300", "PROXIMITY", "Capacitive Proximity Sensor M30",
        7990, 14, 0,
        "lähestymisanturi", "lähestymisanturia",
        "proximity sensor", "proximity sensors",
    ),
    (
        "EM-150", "MOTORS", "Electric Motor 1.5 kW",
        34900, 10, 2,
        "sähkömoottori", "sähkömoottoria",
        "electric motor", "electric motors",
    ),
    (
        "EM-300", "MOTORS", "Electric Motor 3.0 kW",
        52900, 4, 1,
        "sähkömoottori", "sähkömoottoria",
        "electric motor", "electric motors",
    ),
    (
        "EM-550", "MOTORS", "Electric Motor 5.5 kW",
        84900, 2, 0,
        "sähkömoottori", "sähkömoottoria",
        "electric motor", "electric motors",
    ),
    (
        "VFD-150", "DRIVES", "Frequency Converter 1.5 kW",
        29900, 12, 2,
        "taajuusmuuttaja", "taajuusmuuttajasta",
        "frequency converter", "frequency converters",
    ),
    (
        "VFD-300", "DRIVES", "Frequency Converter 3.0 kW",
        44900, 8, 2,
        "taajuusmuuttaja", "taajuusmuuttajasta",
        "frequency converter", "frequency converters",
    ),
    (
        "VFD-550", "DRIVES", "Frequency Converter 5.5 kW",
        64900, 0, 0,
        "taajuusmuuttaja", "taajuusmuuttajasta",
        "frequency converter", "frequency converters",
    ),
    (
        "BV-025", "VALVES", "Ball Valve DN25",
        4250, 80, 5,
        "palloventtiili", "venttiiliä",
        "ball valve", "valves",
    ),
    (
        "BV-050", "VALVES", "Ball Valve DN50",
        7990, 5, 5,
        "palloventtiili", "venttiiliä",
        "ball valve", "valves",
    ),
    (
        "SV-024", "VALVES", "Solenoid Valve 24 V",
        12900, 20, 4,
        "magneettiventtiili", "venttiiliä",
        "solenoid valve", "valves",
    ),
    (
        "BR-6204", "BEARINGS", "Ball Bearing 6204",
        1290, 200, 20,
        "laakeri", "laakerista",
        "ball bearing", "bearings",
    ),
    (
        "BR-6205", "BEARINGS", "Ball Bearing 6205",
        1590, 150, 25,
        "laakeri", "laakerista",
        "ball bearing", "bearings",
    ),
    (
        "BR-6306", "BEARINGS", "Ball Bearing 6306",
        2490, 50, 8,
        "laakeri", "laakerista",
        "ball bearing", "bearings",
    ),
    (
        "HP-010", "PUMPS", "Hydraulic Pump 10 L/min",
        49000, 10, 1,
        "hydraulipumppu", "hydraulipumppua",
        "hydraulic pump", "hydraulic pumps",
    ),
    (
        "HP-025", "PUMPS", "Hydraulic Pump 25 L/min",
        79000, 5, 1,
        "hydraulipumppu", "hydraulipumppua",
        "hydraulic pump", "hydraulic pumps",
    ),
    (
        "HP-050", "PUMPS", "Hydraulic Pump 50 L/min",
        119000, 1, 0,
        "hydraulipumppu", "hydraulipumppua",
        "hydraulic pump", "hydraulic pumps",
    ),
    (
        "RL-024", "ELECTRICAL", "Industrial Relay 24 V",
        1850, 100, 14,
        "rele", "relettä",
        "relay", "relays",
    ),
    (
        "RL-230", "ELECTRICAL", "Industrial Relay 230 V",
        2290, 50, 6,
        "rele", "relettä",
        "relay", "relays",
    ),
    (
        "FU-010", "ELECTRICAL", "Industrial Fuse 10 A",
        490, 300, 50,
        "sulake", "sulaketta",
        "fuse", "fuses",
    ),
    (
        "PLC-100", "AUTOMATION", "Compact PLC Controller",
        45900, 8, 2,
        "ohjelmoitava logiikka", "logiikkaa",
        "PLC controller", "PLC controllers",
    ),
    (
        "PLC-200", "AUTOMATION", "Modular PLC Controller",
        89900, 4, 1,
        "ohjelmoitava logiikka", "logiikkaa",
        "PLC controller", "PLC controllers",
    ),
    (
        "HMI-070", "AUTOMATION", "Industrial HMI Panel 7 inch",
        64900, 6, 1,
        "käyttöpaneeli", "käyttöpaneelia",
        "HMI panel", "HMI panels",
    ),
]


# Customer code, company, contact, email, street, postal code, city.

CUSTOMERS = [
    (
        "CUST-001", "Arctic Manufacturing Oy",
        "Aino Esimerkki", "purchasing@example.com",
        "Testikatu 12", "65100", "Vaasa",
    ),
    (
        "CUST-002", "West Coast Automation Oy",
        "Mikko Malli", "automation@example.com",
        "Mallitie 8", "65200", "Vaasa",
    ),
    (
        "CUST-003", "Nordic Process Systems Oy",
        "Laura Testinen", "process@example.com",
        "Esimerkkitie 4", "33100", "Tampere",
    ),
    (
        "CUST-004", "Baltic Engineering Oy",
        "Antti Esimerkki", "engineering@example.com",
        "Demokatu 18", "20100", "Turku",
    ),
    (
        "CUST-005", "Polar Machinery Oy",
        "Emma Mallinen", "machinery@example.com",
        "Testitie 3", "90100", "Oulu",
    ),
    (
        "CUST-006", "Finnish Conveyor Systems Oy",
        "Jari Testinen", "conveyors@example.com",
        "Mallikuja 5", "40100", "Jyväskylä",
    ),
    (
        "CUST-007", "Northern Robotics Oy",
        "Sara Esimerkki", "robotics@example.com",
        "Demotie 21", "00100", "Helsinki",
    ),
    (
        "CUST-008", "Industrial Flow Solutions Oy",
        "Ville Malli", "flow@example.com",
        "Esimerkkikatu 7", "15100", "Lahti",
    ),
    (
        "CUST-009", "Lake District Controls Oy",
        "Elina Testinen", "controls@example.com",
        "Mallipolku 9", "70100", "Kuopio",
    ),
    (
        "CUST-010", "Ostrobothnia Equipment Oy",
        "Aleksi Esimerkki", "equipment@example.com",
        "Testikuja 2", "60100", "Seinäjoki",
    ),
]


# Customer code, category code, minimum quantity, discount in basis points.

DISCOUNT_RULES = [
    ("CUST-001", None, 1, 500),
    ("CUST-002", None, 1, 750),
    ("CUST-003", None, 1, 1000),
    (None, "PRESSURE", 10, 500),
    (None, "BEARINGS", 50, 1000),
    (None, "MOTORS", 5, 500),
]
