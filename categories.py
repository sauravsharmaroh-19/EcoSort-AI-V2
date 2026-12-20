"""Shared taxonomy for training, prediction and the interface."""
CATEGORIES = {
    "plastic": {"name": "Plastic", "icon": "♳", "color": "#2d8acf", "examples": "Bottles, clean tubs, packaging", "tip": "Empty and clean containers. Check whether your local recycling program accepts the plastic type."},
    "paper": {"name": "Paper", "icon": "▤", "color": "#be8a38", "examples": "Newspapers, paper, cardboard", "tip": "Keep paper clean and dry. Greasy or contaminated paper may need a different disposal route."},
    "metal": {"name": "Metal", "icon": "◇", "color": "#657c99", "examples": "Food tins, drink cans, foil", "tip": "Empty and rinse accepted metal containers. Handle sharp edges carefully."},
    "glass": {"name": "Glass", "icon": "◉", "color": "#2a9c8b", "examples": "Glass bottles and jars", "tip": "Separate bottles and jars from other types of glass. Follow local instructions for broken glass."},
    "organic": {"name": "Organic", "icon": "❧", "color": "#5c9d43", "examples": "Fruit and vegetable scraps", "tip": "Use an approved food-waste or compost collection route where available."},
    "electronic": {"name": "Electronic waste", "icon": "⌁", "color": "#7256a5", "examples": "Chargers, cables, adapters, devices", "tip": "Do not use ordinary paper or plastic recycling for electronic devices. Check a suitable local electronics collection service and any separate battery requirements."},
    "other": {"name": "Other / unsupported", "icon": "?", "color": "#8a786b", "examples": "Shoes, textiles, unfamiliar or mixed items", "tip": "Identify the item manually and check local collection rules. This category is not a disposal instruction."},
}
LABELS = sorted(CATEGORIES)
