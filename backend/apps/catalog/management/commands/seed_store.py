import random
from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from apps.accounts.models import Address, CustomerProfile, Role, User
from apps.catalog.models import Category, Product, ProductImage, ProductVariant, Review
from apps.inventory.models import Inventory, InventoryTransaction
from apps.orders.models import Order, OrderItem, OrderStatusHistory, Shipment
from apps.payments.models import Payment
from apps.promotions.models import Coupon, StoreConfig


CATEGORIES_DATA = [
    {
        "name": "Audio",
        "slug": "audio",
        "description": "Precision-tuned wireless headphones, studio monitors, and acoustic essentials.",
        "image_url": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=900&q=80",
        "sort_order": 1,
        "is_featured": True,
        "subs": [
            {"name": "Headphones", "slug": "headphones"},
            {"name": "Speakers", "slug": "speakers"},
        ],
    },
    {
        "name": "Workspace",
        "slug": "workspace",
        "description": "Architectural desk hardware, mechanical keyboards, and calm productivity tools.",
        "image_url": "https://images.unsplash.com/photo-1587829741301-dc798b83add3?auto=format&fit=crop&w=900&q=80",
        "sort_order": 2,
        "is_featured": True,
        "subs": [
            {"name": "Keyboards", "slug": "keyboards"},
            {"name": "Desk Mats & Stands", "slug": "desk-mats"},
        ],
    },
    {
        "name": "Carry",
        "slug": "carry",
        "description": "Weatherproof backpacks, full-grain leather sleeves, and modular travel gear.",
        "image_url": "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=900&q=80",
        "sort_order": 3,
        "is_featured": True,
        "subs": [
            {"name": "Backpacks", "slug": "backpacks"},
            {"name": "Tech Pouches", "slug": "tech-pouches"},
        ],
    },
    {
        "name": "Lighting",
        "slug": "lighting",
        "description": "Warm ambient task lamps and sculptural illumination for modern interiors.",
        "image_url": "https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=900&q=80",
        "sort_order": 4,
        "is_featured": True,
        "subs": [],
    },
    {
        "name": "Homeware",
        "slug": "homeware",
        "description": "Stoneware vessels, insulated drinkware, and quiet everyday objects for the home.",
        "image_url": "https://images.unsplash.com/photo-1514228742587-6b1558fcca3d?auto=format&fit=crop&w=900&q=80",
        "sort_order": 5,
        "is_featured": True,
        "subs": [],
    },
    {
        "name": "Accessories",
        "slug": "accessories",
        "description": "Minimalist watches, GaN chargers, and tactile everyday carry accents.",
        "image_url": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=900&q=80",
        "sort_order": 6,
        "is_featured": True,
        "subs": [],
    },
]


PRODUCTS_DATA = [
    {
        "name": "Sora ANC Studio Headphones",
        "slug": "sora-anc-studio-headphones",
        "sku_prefix": "KORA-AUD-001",
        "brand": "KORA Acoustics",
        "category": "headphones",
        "short_description": "Hybrid active noise cancellation with 50-hour battery and memory foam cups.",
        "description": "Engineered for deep focus and effortless listening. Sora combines custom 40mm beryllium-coated drivers with adaptive hybrid ANC that quiets city commutes while preserving natural vocal warmth. Crafted from anodized aluminum and supple vegan leather for all-day comfort.",
        "base_price": "18999.00",
        "compare_at_price": "22999.00",
        "tax_rate": "18.00",
        "hsn_code": "8518",
        "is_featured": True,
        "is_bestseller": True,
        "image_url": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=1000&q=80",
        "gallery": [
            "https://images.unsplash.com/photo-1484704849700-f032a568e944?auto=format&fit=crop&w=1000&q=80",
            "https://images.unsplash.com/photo-1546435770-a3e426bf472b?auto=format&fit=crop&w=1000&q=80",
        ],
        "highlights": [
            "40mm custom beryllium-coated dynamic drivers",
            "Adaptive hybrid ANC up to -42dB reduction",
            "50-hour wireless playback with fast USB-C charging",
            "Multipoint Bluetooth 5.4 & lossless USB-C audio",
        ],
        "specifications": {
            "Weight": "268 g",
            "Driver Size": "40 mm",
            "Battery Life": "50 hrs (ANC off) / 38 hrs (ANC on)",
            "Connectivity": "Bluetooth 5.4, 3.5mm, USB-C",
            "Warranty": "2 Years",
        },
        "variants": [
            {"name": "Obsidian Black", "color": "Obsidian Black", "color_hex": "#1A1A1A", "price": "18999.00", "stock": 28, "default": True},
            {"name": "Sandstone Silver", "color": "Sandstone Silver", "color_hex": "#C8C2B8", "price": "18999.00", "stock": 14, "default": False},
            {"name": "Forest Slate", "color": "Forest Slate", "color_hex": "#2F4538", "price": "19499.00", "stock": 4, "default": False},
        ],
    },
    {
        "name": "Monolith Bluetooth Reference Speaker",
        "slug": "monolith-bluetooth-speaker",
        "sku_prefix": "KORA-AUD-002",
        "brand": "KORA Acoustics",
        "category": "speakers",
        "short_description": "Architectural aluminum chassis housing a room-filling 60W tri-amp soundstage.",
        "description": "Designed to disappear into calm interiors until you press play. Monolith pairs a solid brushed-aluminum cabinet with a woven Kvadrat acoustic grille and DSP-tuned bass extension for balanced clarity at every volume.",
        "base_price": "14499.00",
        "compare_at_price": "16999.00",
        "tax_rate": "18.00",
        "hsn_code": "8518",
        "is_featured": True,
        "is_new_arrival": True,
        "image_url": "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?auto=format&fit=crop&w=1000&q=80",
        "gallery": [
            "https://images.unsplash.com/photo-1545454675-3531b543be5d?auto=format&fit=crop&w=1000&q=80",
        ],
        "highlights": [
            "60W Class-D tri-amplified acoustic architecture",
            "Woven Scandinavian acoustic fabric grille",
            "Stereo pairing for dual-speaker soundstage",
            "18-hour rechargeable battery life",
        ],
        "specifications": {
            "Output Power": "60 W RMS",
            "Frequency Response": "42 Hz – 22 kHz",
            "Dimensions": "260 × 125 × 82 mm",
            "Water Resistance": "IPX4 Splashproof",
            "Warranty": "2 Years",
        },
        "variants": [
            {"name": "Charcoal Weave", "color": "Charcoal", "color_hex": "#2B2B29", "price": "14499.00", "stock": 18, "default": True},
            {"name": "Warm Oat", "color": "Warm Oat", "color_hex": "#D8D1C5", "price": "14499.00", "stock": 11, "default": False},
        ],
    },
    {
        "name": "Pulse True Wireless Earbuds Pro",
        "slug": "pulse-true-wireless-earbuds",
        "sku_prefix": "KORA-AUD-003",
        "brand": "KORA Acoustics",
        "category": "headphones",
        "short_description": "Featherlight ANC earbuds with ceramic-touch controls and wireless Qi charging.",
        "description": "Precision ergonomics meet studio tuning. Pulse Earbuds seal comfortably with three liquid-silicone tip sizes and deliver crisp spatial audio, crystal-clear beamforming calls, and a pocketable matte-metal case.",
        "base_price": "7999.00",
        "compare_at_price": "9999.00",
        "tax_rate": "18.00",
        "hsn_code": "8518",
        "is_bestseller": True,
        "image_url": "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?auto=format&fit=crop&w=1000&q=80",
        "gallery": [],
        "highlights": [
            "6-mic AI noise-cancelling call array",
            "32-hour total battery with Qi charging case",
            "IPX5 sweat and rain resistance",
            "Transparency mode for ambient awareness",
        ],
        "specifications": {
            "Earbud Weight": "4.8 g each",
            "Codec": "AAC, SBC, LDAC",
            "Battery": "8h buds / 32h total",
            "Warranty": "1 Year",
        },
        "variants": [
            {"name": "Matte Black", "color": "Matte Black", "color_hex": "#161616", "price": "7999.00", "stock": 35, "default": True},
            {"name": "Chalk White", "color": "Chalk White", "color_hex": "#F1EFEA", "price": "7999.00", "stock": 22, "default": False},
        ],
    },
    {
        "name": "Takt 75 Mechanical Keyboard",
        "slug": "takt-75-mechanical-keyboard",
        "sku_prefix": "KORA-WRK-001",
        "brand": "KORA Studio",
        "category": "keyboards",
        "short_description": "CNC-machined aluminum 75% wireless keyboard with hot-swappable tactile switches.",
        "description": "Every keystroke tuned to feel deliberate and remarkably quiet. Takt 75 features a gasket-mounted aluminum chassis, double-shot PBT keycaps, rotary brass volume dial, and seamless switching across three devices.",
        "base_price": "12499.00",
        "compare_at_price": "14999.00",
        "tax_rate": "18.00",
        "hsn_code": "8471",
        "is_featured": True,
        "is_bestseller": True,
        "image_url": "https://images.unsplash.com/photo-1587829741301-dc798b83add3?auto=format&fit=crop&w=1000&q=80",
        "gallery": [
            "https://images.unsplash.com/photo-1618384887929-16ec33fab9ef?auto=format&fit=crop&w=1000&q=80",
        ],
        "highlights": [
            "CNC 6063 anodized aluminum case with brass weight",
            "Gasket-mounted plate with acoustic silicone dampening",
            "Hot-swappable 5-pin PCB (QMK/VIA compatible)",
            "Tri-mode: 2.4GHz, Bluetooth 5.2, and USB-C wired",
        ],
        "specifications": {
            "Layout": "75% Compact (82 keys)",
            "Keycaps": "Double-shot PBT",
            "Weight": "1.65 kg",
            "Battery": "4000 mAh",
            "Warranty": "2 Years",
        },
        "variants": [
            {"name": "Graphite / Tactile Brown", "color": "Graphite", "color_hex": "#343538", "price": "12499.00", "stock": 19, "default": True},
            {"name": "Bone / Linear Red", "color": "Bone", "color_hex": "#E3DED4", "price": "12499.00", "stock": 3, "default": False},
            {"name": "Sage / Silent Peach", "color": "Sage", "color_hex": "#7E8F81", "price": "12999.00", "stock": 10, "default": False},
        ],
    },
    {
        "name": "Atelier Merino Wool Desk Mat",
        "slug": "atelier-merino-desk-mat",
        "sku_prefix": "KORA-WRK-002",
        "brand": "KORA Studio",
        "category": "desk-mats",
        "short_description": "Pressed German merino felt and natural cork base that anchors any workspace.",
        "description": "Soft beneath the wrists yet structured enough for effortless mouse glide. Our 4mm desk mat absorbs keyboard acoustics and protects solid-wood surfaces with a sustainable non-slip cork underside.",
        "base_price": "2499.00",
        "compare_at_price": "2999.00",
        "tax_rate": "12.00",
        "hsn_code": "5602",
        "is_new_arrival": True,
        "image_url": "https://images.unsplash.com/photo-1593640495253-23196b27a87f?auto=format&fit=crop&w=1000&q=80",
        "gallery": [],
        "highlights": [
            "100% cruelty-free pressed merino wool felt",
            "Natural non-slip cork backing layer",
            "Acoustic dampening for mechanical keyboards",
            "Precision laser-cut anti-fray edges",
        ],
        "specifications": {
            "Thickness": "4 mm",
            "Material": "Merino Felt & Cork",
            "Origin": "Crafted in India",
        },
        "variants": [
            {"name": "Anthracite / Medium (80×35cm)", "color": "Anthracite", "color_hex": "#3D3D3D", "size": "Medium", "price": "2499.00", "stock": 40, "default": True},
            {"name": "Anthracite / Large (95×40cm)", "color": "Anthracite", "color_hex": "#3D3D3D", "size": "Large", "price": "2999.00", "stock": 25, "default": False},
            {"name": "Heather Grey / Large (95×40cm)", "color": "Heather Grey", "color_hex": "#9E9B95", "size": "Large", "price": "2999.00", "stock": 18, "default": False},
        ],
    },
    {
        "name": "Axis Aluminum Laptop Stand",
        "slug": "axis-aluminum-laptop-stand",
        "sku_prefix": "KORA-WRK-003",
        "brand": "KORA Studio",
        "category": "desk-mats",
        "short_description": "Ergonomic cantilevered stand machined from a single block of recycled aluminum.",
        "description": "Elevate your display to eye level without visual clutter. Axis features micro-beaded silicone inlays, open-back airflow for cool thermals, and a hidden rear channel to route charging cables neatly.",
        "base_price": "3899.00",
        "compare_at_price": "4499.00",
        "tax_rate": "18.00",
        "hsn_code": "7616",
        "image_url": "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?auto=format&fit=crop&w=1000&q=80",
        "gallery": [],
        "highlights": [
            "Fits 11\" to 17\" laptops securely",
            "Raises screen by 150 mm for ergonomic posture",
            "Integrated rear cable-routing pass-through",
            "Bead-blasted matte finish matches modern laptops",
        ],
        "specifications": {
            "Material": "Recycled 6061 Aluminum",
            "Max Load": "6 kg",
            "Weight": "720 g",
        },
        "variants": [
            {"name": "Space Grey", "color": "Space Grey", "color_hex": "#525357", "price": "3899.00", "stock": 22, "default": True},
            {"name": "Natural Silver", "color": "Silver", "color_hex": "#C9CACD", "price": "3899.00", "stock": 16, "default": False},
        ],
    },
    {
        "name": "Nomad 24L Weatherproof Backpack",
        "slug": "nomad-24l-backpack",
        "sku_prefix": "KORA-CRY-001",
        "brand": "KORA Carry",
        "category": "backpacks",
        "short_description": "Recycled Cordura shell, clamshell opening, and suspended 16\" laptop vault.",
        "description": "Built for workdays that turn into weekend flights. Nomad 24L opens completely flat for effortless packing, keeps electronics cushioned inside a micro-fleece suspended compartment, and shrugs off monsoon showers with sealed YKK AquaGuard zippers.",
        "base_price": "8999.00",
        "compare_at_price": "10499.00",
        "tax_rate": "18.00",
        "hsn_code": "4202",
        "is_featured": True,
        "is_bestseller": True,
        "image_url": "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=1000&q=80",
        "gallery": [
            "https://images.unsplash.com/photo-1622560480605-d83c853bc5c3?auto=format&fit=crop&w=1000&q=80",
        ],
        "highlights": [
            "Weather-resistant 840D recycled ballistic nylon",
            "Dedicated suspended 16-inch laptop compartment",
            "Magnetic sternum strap & breathable air-channel back",
            "Hidden passport pocket & luggage pass-through",
        ],
        "specifications": {
            "Capacity": "24 Liters",
            "Weight": "1.15 kg",
            "Dimensions": "49 × 31 × 17 cm",
            "Zippers": "YKK AquaGuard",
            "Warranty": "5 Years",
        },
        "variants": [
            {"name": "Slate Black", "color": "Slate Black", "color_hex": "#202124", "price": "8999.00", "stock": 20, "default": True},
            {"name": "Olive Drab", "color": "Olive Drab", "color_hex": "#4B533E", "price": "8999.00", "stock": 12, "default": False},
            {"name": "Desert Clay", "color": "Desert Clay", "color_hex": "#A67C5B", "price": "9299.00", "stock": 4, "default": False},
        ],
    },
    {
        "name": "Folio Modular Tech Organizer",
        "slug": "folio-tech-organizer",
        "sku_prefix": "KORA-CRY-002",
        "brand": "KORA Carry",
        "category": "tech-pouches",
        "short_description": "Accordion-style zip pouch that tames chargers, SSDs, cables, and pens.",
        "description": "Stop digging to the bottom of your bag. Folio opens to a crisp 180-degree view with elastic loops, magnetic slip pockets for power banks, and a soft-lined divider built to protect your phone or glasses on the move.",
        "base_price": "2199.00",
        "compare_at_price": "2699.00",
        "tax_rate": "18.00",
        "hsn_code": "4202",
        "is_new_arrival": True,
        "image_url": "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?auto=format&fit=crop&w=1000&q=80",
        "gallery": [],
        "highlights": [
            "Wide clamshell opening for instant visibility",
            "7 elastic cable loops + magnetic slip pocket",
            "Water-repellent recycled ripstop exterior",
        ],
        "specifications": {
            "Dimensions": "22 × 13 × 7 cm",
            "Weight": "195 g",
            "Material": "Recycled Ripstop Nylon",
        },
        "variants": [
            {"name": "Ink Black", "color": "Ink Black", "color_hex": "#1B1B1D", "price": "2199.00", "stock": 38, "default": True},
            {"name": "Warm Taupe", "color": "Warm Taupe", "color_hex": "#B2A598", "price": "2199.00", "stock": 24, "default": False},
        ],
    },
    {
        "name": "Helios Architectural Desk Lamp",
        "slug": "helios-architectural-desk-lamp",
        "sku_prefix": "KORA-LGT-001",
        "brand": "KORA Living",
        "category": "lighting",
        "short_description": "High-CRI stepless dimmer lamp with weighted base and solid brass pivot.",
        "description": "Thoughtful light changes how a room feels. Helios casts a wide, flicker-free pool of warm 2700K to crisp 4000K illumination with CRI 97+ color accuracy—balanced on a heavy spun-steel base with tactile rotary dimming.",
        "base_price": "6499.00",
        "compare_at_price": "7999.00",
        "tax_rate": "12.00",
        "hsn_code": "9405",
        "is_featured": True,
        "image_url": "https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=1000&q=80",
        "gallery": [],
        "highlights": [
            "CRI 97+ flicker-free studio-grade LED array",
            "Stepless rotary dimmer (2700K – 4000K)",
            "Precision-machined solid brass tension joint",
            "Braided linen power cord",
        ],
        "specifications": {
            "Color Temperature": "2700K – 4000K",
            "Brightness": "650 Lumens",
            "Material": "Spun Steel & Brass",
            "Warranty": "2 Years",
        },
        "variants": [
            {"name": "Matte Chalk & Brass", "color": "Chalk", "color_hex": "#EFECE6", "price": "6499.00", "stock": 14, "default": True},
            {"name": "Obsidian & Brass", "color": "Obsidian", "color_hex": "#1E1E1E", "price": "6499.00", "stock": 9, "default": False},
        ],
    },
    {
        "name": "Luma Cordless Table Lantern",
        "slug": "luma-cordless-table-lantern",
        "sku_prefix": "KORA-LGT-002",
        "brand": "KORA Living",
        "category": "lighting",
        "short_description": "Rechargeable ambient glow crafted from mouth-blown opal glass and anodized steel.",
        "description": "Carry calm evening light from dining table to balcony. Luma offers three warm candle-like brightness tiers, a 24-hour battery, and effortless USB-C charging on its sculpted dock.",
        "base_price": "4299.00",
        "compare_at_price": "4999.00",
        "tax_rate": "12.00",
        "hsn_code": "9405",
        "is_new_arrival": True,
        "image_url": "https://images.unsplash.com/photo-1513506003901-1e6a229e2d15?auto=format&fit=crop&w=1000&q=80",
        "gallery": [],
        "highlights": [
            "Mouth-blown satin opal glass diffuser",
            "Up to 24 hours on a single charge",
            "3-stage touch dimmer (2200K warm amber)",
        ],
        "specifications": {
            "Height": "215 mm",
            "Battery": "2600 mAh Li-ion",
            "Charging": "USB-C Dock",
        },
        "variants": [
            {"name": "Burnished Bronze", "color": "Bronze", "color_hex": "#8B5E3C", "price": "4299.00", "stock": 17, "default": True},
            {"name": "Brushed Graphite", "color": "Graphite", "color_hex": "#3B3C3E", "price": "4299.00", "stock": 13, "default": False},
        ],
    },
    {
        "name": "Kanso Ceramic Pour-Over Set",
        "slug": "kanso-ceramic-pour-over-set",
        "sku_prefix": "KORA-HME-001",
        "brand": "KORA Living",
        "category": "homeware",
        "short_description": "Wheel-thrown stoneware dripper, 600ml server, and matching tasting mugs.",
        "description": "Slow down the morning ritual. Each Kanso vessel is high-fired in small batches using speckled mineral stoneware with a raw unglazed foot and silky satin glaze inside.",
        "base_price": "3299.00",
        "compare_at_price": "3899.00",
        "tax_rate": "12.00",
        "hsn_code": "6912",
        "is_featured": True,
        "image_url": "https://images.unsplash.com/photo-1514228742587-6b1558fcca3d?auto=format&fit=crop&w=1000&q=80",
        "gallery": [],
        "highlights": [
            "Small-batch wheel-thrown speckled stoneware",
            "Fits standard V60 #02 paper filters",
            "Dishwasher & microwave safe",
        ],
        "specifications": {
            "Server Capacity": "600 ml",
            "Includes": "Dripper, Server, 2 Mugs",
            "Finish": "Satin Mineral Glaze",
        },
        "variants": [
            {"name": "Speckled Chalk", "color": "Speckled Chalk", "color_hex": "#EAE5DC", "price": "3299.00", "stock": 21, "default": True},
            {"name": "Raw Charcoal", "color": "Raw Charcoal", "color_hex": "#2E2D2B", "price": "3299.00", "stock": 15, "default": False},
        ],
    },
    {
        "name": "Thermal Double-Wall Carafe",
        "slug": "thermal-double-wall-carafe",
        "sku_prefix": "KORA-HME-002",
        "brand": "KORA Living",
        "category": "homeware",
        "short_description": "Vacuum-insulated 1L matte stainless carafe with solid walnut handle.",
        "description": "Keeps pour-over coffee piping hot for 10 hours or cold brew crisp for 20. Precision drip-free spout and an oiled American walnut handle bring tactile warmth to the table.",
        "base_price": "2799.00",
        "compare_at_price": "3299.00",
        "tax_rate": "12.00",
        "hsn_code": "9617",
        "image_url": "https://images.unsplash.com/photo-1602143407151-7111542de6e8?auto=format&fit=crop&w=1000&q=80",
        "gallery": [],
        "highlights": [
            "Food-grade 304 double-wall vacuum steel",
            "Keeps hot 10 hrs / cold 20 hrs",
            "Oiled walnut handle & drip-free spout",
        ],
        "specifications": {
            "Capacity": "1000 ml",
            "Material": "Stainless Steel & Walnut",
        },
        "variants": [
            {"name": "Matte Black / Walnut", "color": "Matte Black", "color_hex": "#1A1A1A", "price": "2799.00", "stock": 30, "default": True},
            {"name": "Stone White / Walnut", "color": "Stone White", "color_hex": "#E7E4DE", "price": "2799.00", "stock": 18, "default": False},
        ],
    },
    {
        "name": "Vesper Minimalist Field Watch",
        "slug": "vesper-minimalist-field-watch",
        "sku_prefix": "KORA-ACC-001",
        "brand": "KORA Time",
        "category": "accessories",
        "short_description": "Sapphire-crystal 39mm timepiece with Japanese automatic movement and Horween strap.",
        "description": "Restrained typography, luminous syringe hands, and a brushed 316L steel case. Vesper strips the dress watch down to pure proportion—equally at home in boardrooms and weekend escapes.",
        "base_price": "15999.00",
        "compare_at_price": "18999.00",
        "tax_rate": "18.00",
        "hsn_code": "9102",
        "is_featured": True,
        "is_bestseller": True,
        "image_url": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=1000&q=80",
        "gallery": [],
        "highlights": [
            "Miyota 9015 automatic movement (42h reserve)",
            "Domed anti-reflective sapphire crystal",
            "100m / 10 ATM water resistance",
            "Quick-release vegetable-tanned leather strap",
        ],
        "specifications": {
            "Case Diameter": "39 mm",
            "Case Thickness": "9.8 mm",
            "Strap Width": "20 mm",
            "Warranty": "3 Years",
        },
        "variants": [
            {"name": "Ivory Dial / Saddle Strap", "color": "Ivory", "color_hex": "#EFE9DC", "price": "15999.00", "stock": 11, "default": True},
            {"name": "Obsidian Dial / Black Strap", "color": "Obsidian", "color_hex": "#1B1B1B", "price": "15999.00", "stock": 2, "default": False},
        ],
    },
    {
        "name": "Volt 100W GaN Travel Charger",
        "slug": "volt-100w-gan-charger",
        "sku_prefix": "KORA-ACC-002",
        "brand": "KORA Studio",
        "category": "accessories",
        "short_description": "Compact 4-port GaN wall adapter powering laptops, tablets, and phones simultaneously.",
        "description": "One pocket-sized brick replaces every charger in your carry-on. Next-generation Gallium Nitride circuitry runs cooler and 45% smaller than conventional adapters while delivering intelligent PD 3.0 power distribution.",
        "base_price": "3999.00",
        "compare_at_price": "4699.00",
        "tax_rate": "18.00",
        "hsn_code": "8504",
        "image_url": "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?auto=format&fit=crop&w=1000&q=80",
        "gallery": [],
        "highlights": [
            "3× USB-C + 1× USB-A simultaneous fast charging",
            "100W max single-port output for MacBook Pro",
            "Surge, thermal & short-circuit protection",
            "Interchangeable IN/US/EU/UK plug kit included",
        ],
        "specifications": {
            "Max Output": "100 W PD 3.0",
            "Weight": "205 g",
            "Warranty": "2 Years",
        },
        "variants": [
            {"name": "Graphite Matte", "color": "Graphite", "color_hex": "#303134", "price": "3999.00", "stock": 33, "default": True},
        ],
    },
]


SAMPLE_REVIEWS = [
    ("Remarkably refined build quality", "Feels far above its price bracket. Packaging was thoughtful and delivery to Bengaluru took under 48 hours.", 5),
    ("Quiet luxury done right", "Clean aesthetics with zero gimmicks. I use it every single day at my studio desk and it still looks brand new.", 5),
    ("Great value, minor wish", "Sound/finish is superb and feels very premium. Would love one more colorway in the next drop.", 4),
    ("Exceeded expectations", "Was skeptical ordering online without seeing it in person, but the materials and weight immediately won me over.", 5),
]


class Command(BaseCommand):
    help = "Seed KORA e-commerce database with demo catalog, users, coupons, and analytics orders."

    @transaction.atomic
    def handle(self, *args, **options):
        StoreConfig.get_solo()

        # 1. Users
        admin, created = User.objects.get_or_create(
            email="admin@kora.example.com",
            defaults={
                "first_name": "Ananya",
                "last_name": "Rao",
                "phone": "+91 98450 00001",
                "role": Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "email_verified": True,
            },
        )
        if created:
            admin.set_password("Admin@12345")
            admin.save()
            CustomerProfile.objects.get_or_create(user=admin)

        customer, created = User.objects.get_or_create(
            email="aarav@example.com",
            defaults={
                "first_name": "Aarav",
                "last_name": "Mehta",
                "phone": "+91 98765 43210",
                "role": Role.CUSTOMER,
                "email_verified": True,
            },
        )
        if created:
            customer.set_password("Customer@12345")
            customer.save()
            CustomerProfile.objects.get_or_create(user=customer)

        priya, created = User.objects.get_or_create(
            email="priya@example.com",
            defaults={
                "first_name": "Priya",
                "last_name": "Sharma",
                "phone": "+91 98200 11223",
                "role": Role.CUSTOMER,
                "email_verified": True,
            },
        )
        if created:
            priya.set_password("Customer@12345")
            priya.save()
            CustomerProfile.objects.get_or_create(user=priya)

        addr1, _ = Address.objects.get_or_create(
            user=customer,
            label="Home",
            defaults={
                "address_type": Address.AddressType.HOME,
                "recipient_name": "Aarav Mehta",
                "phone": "+91 98765 43210",
                "line1": "402, Indiranagar Heights, 12th Main",
                "line2": "HAL 2nd Stage",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560038",
                "country": "India",
                "is_default_shipping": True,
                "is_default_billing": True,
            },
        )
        Address.objects.get_or_create(
            user=customer,
            label="Studio",
            defaults={
                "address_type": Address.AddressType.WORK,
                "recipient_name": "Aarav Mehta",
                "phone": "+91 98765 43210",
                "line1": "Floor 3, Koramangala 4th Block",
                "city": "Bengaluru",
                "state": "Karnataka",
                "postal_code": "560034",
                "country": "India",
            },
        )

        # 2. Categories
        category_map = {}
        for cat_data in CATEGORIES_DATA:
            cat, _ = Category.objects.update_or_create(
                slug=cat_data["slug"],
                defaults={
                    "name": cat_data["name"],
                    "description": cat_data["description"],
                    "image_url": cat_data["image_url"],
                    "sort_order": cat_data["sort_order"],
                    "is_featured": cat_data["is_featured"],
                    "is_active": True,
                },
            )
            category_map[cat.slug] = cat
            for sub in cat_data["subs"]:
                sc, _ = Category.objects.update_or_create(
                    slug=sub["slug"],
                    defaults={
                        "name": sub["name"],
                        "parent": cat,
                        "image_url": cat_data["image_url"],
                        "is_active": True,
                    },
                )
                category_map[sc.slug] = sc

        # 3. Products, Variants, Images, Inventory, Reviews
        created_products = []
        for idx, pdata in enumerate(PRODUCTS_DATA):
            product, _ = Product.objects.update_or_create(
                slug=pdata["slug"],
                defaults={
                    "name": pdata["name"],
                    "sku_prefix": pdata["sku_prefix"],
                    "brand": pdata["brand"],
                    "category": category_map[pdata["category"]],
                    "short_description": pdata["short_description"],
                    "description": pdata["description"],
                    "highlights": pdata.get("highlights", []),
                    "specifications": pdata.get("specifications", {}),
                    "base_price": Decimal(pdata["base_price"]),
                    "compare_at_price": Decimal(pdata["compare_at_price"]) if pdata.get("compare_at_price") else None,
                    "tax_rate": Decimal(pdata["tax_rate"]),
                    "hsn_code": pdata.get("hsn_code", "8518"),
                    "is_featured": pdata.get("is_featured", False),
                    "is_new_arrival": pdata.get("is_new_arrival", False),
                    "is_bestseller": pdata.get("is_bestseller", False),
                    "is_active": True,
                },
            )
            if not product.images.exists():
                ProductImage.objects.create(
                    product=product,
                    image_url=pdata["image_url"],
                    alt_text=product.name,
                    is_primary=True,
                    sort_order=0,
                )
                for g_idx, g_url in enumerate(pdata.get("gallery", []), start=1):
                    ProductImage.objects.create(
                        product=product,
                        image_url=g_url,
                        alt_text=f"{product.name} view {g_idx}",
                        is_primary=False,
                        sort_order=g_idx,
                    )

            for v_idx, vdata in enumerate(pdata["variants"], start=1):
                sku = f"{pdata['sku_prefix']}-V{v_idx}"
                variant, _ = ProductVariant.objects.update_or_create(
                    sku=sku,
                    defaults={
                        "product": product,
                        "name": vdata["name"],
                        "color": vdata.get("color", ""),
                        "color_hex": vdata.get("color_hex", ""),
                        "size": vdata.get("size", ""),
                        "price": Decimal(vdata["price"]),
                        "compare_at_price": Decimal(pdata["compare_at_price"]) if pdata.get("compare_at_price") else None,
                        "image_url": pdata["image_url"],
                        "is_default": vdata.get("default", False),
                        "is_active": True,
                    },
                )
                inv, inv_created = Inventory.objects.get_or_create(
                    variant=variant,
                    defaults={
                        "quantity_on_hand": vdata["stock"],
                        "low_stock_threshold": 5,
                    },
                )
                if inv_created:
                    InventoryTransaction.objects.create(
                        inventory=inv,
                        quantity_delta=vdata["stock"],
                        balance_after=vdata["stock"],
                        reason=InventoryTransaction.Reason.INITIAL,
                        note="Initial seed stock",
                    )

            if not product.reviews.exists():
                title, comment, rating = SAMPLE_REVIEWS[idx % len(SAMPLE_REVIEWS)]
                Review.objects.create(
                    product=product,
                    user=customer,
                    rating=rating,
                    title=title,
                    comment=comment,
                    is_verified_purchase=True,
                    status=Review.Status.APPROVED,
                )
                title2, comment2, rating2 = SAMPLE_REVIEWS[(idx + 1) % len(SAMPLE_REVIEWS)]
                Review.objects.create(
                    product=product,
                    user=priya,
                    rating=rating2,
                    title=title2,
                    comment=comment2,
                    is_verified_purchase=True,
                    status=Review.Status.APPROVED,
                )
                product.refresh_rating_stats()
            created_products.append(product)

        # 4. Coupons
        coupons = [
            {
                "code": "WELCOME10",
                "title": "10% off your first order",
                "description": "Enjoy 10% savings on orders above ₹1,999 (up to ₹2,000 off).",
                "discount_type": Coupon.DiscountType.PERCENTAGE,
                "discount_value": Decimal("10.00"),
                "min_order_amount": Decimal("1999.00"),
                "max_discount_amount": Decimal("2000.00"),
                "usage_limit": 500,
                "per_user_limit": 2,
                "expires_at": timezone.now() + timedelta(days=180),
            },
            {
                "code": "SAVE500",
                "title": "Flat ₹500 off orders above ₹4,999",
                "description": "Instant ₹500 discount at checkout.",
                "discount_type": Coupon.DiscountType.FIXED,
                "discount_value": Decimal("500.00"),
                "min_order_amount": Decimal("4999.00"),
                "usage_limit": 300,
                "per_user_limit": 3,
                "expires_at": timezone.now() + timedelta(days=120),
            },
            {
                "code": "STUDIO15",
                "title": "15% off workspace & audio upgrades",
                "description": "15% off on orders above ₹9,999 (capped at ₹3,500).",
                "discount_type": Coupon.DiscountType.PERCENTAGE,
                "discount_value": Decimal("15.00"),
                "min_order_amount": Decimal("9999.00"),
                "max_discount_amount": Decimal("3500.00"),
                "usage_limit": 200,
                "per_user_limit": 1,
                "expires_at": timezone.now() + timedelta(days=90),
            },
        ]
        for cdata in coupons:
            Coupon.objects.update_or_create(code=cdata["code"], defaults=cdata)

        # 5. Seed sample historical orders for dashboard analytics
        if not Order.objects.exists():
            rng = random.Random(42)
            statuses = [
                Order.Status.DELIVERED,
                Order.Status.DELIVERED,
                Order.Status.SHIPPED,
                Order.Status.CONFIRMED,
                Order.Status.DELIVERED,
                Order.Status.PROCESSING,
                Order.Status.DELIVERED,
                Order.Status.DELIVERED,
            ]
            for i, st in enumerate(statuses):
                order_user = customer if i % 2 == 0 else priya
                days_ago = 2 + i * 3
                placed = timezone.now() - timedelta(days=days_ago)
                chosen = rng.sample(created_products, k=rng.choice([1, 2]))
                subtotal = Decimal("0.00")
                tax_total = Decimal("0.00")
                items_spec = []
                for p in chosen:
                    v = p.variants.first()
                    qty = 1
                    sub = v.price * qty
                    tax = (sub * p.tax_rate / Decimal("100")).quantize(Decimal("0.01"))
                    subtotal += sub
                    tax_total += tax
                    items_spec.append((p, v, qty, tax, sub + tax))

                shipping_fee = Decimal("0.00") if subtotal >= Decimal("2999") else Decimal("149.00")
                total = subtotal + tax_total + shipping_fee
                order_num = f"KORA-SEED-{1001 + i}"
                order = Order.objects.create(
                    order_number=order_num,
                    invoice_number=f"INV-SEED-{1001 + i}",
                    user=order_user,
                    status=st,
                    payment_method=Order.PaymentMethod.RAZORPAY if i % 3 != 0 else Order.PaymentMethod.COD,
                    payment_status=Order.PaymentStatus.PAID if st in {Order.Status.DELIVERED, Order.Status.SHIPPED, Order.Status.CONFIRMED} else Order.PaymentStatus.PENDING,
                    shipping_method=Order.ShippingMethod.STANDARD,
                    shipping_address=addr1.to_snapshot(),
                    billing_address=addr1.to_snapshot(),
                    subtotal=subtotal,
                    tax_amount=tax_total,
                    cgst_amount=(tax_total / 2).quantize(Decimal("0.01")),
                    sgst_amount=(tax_total / 2).quantize(Decimal("0.01")),
                    shipping_fee=shipping_fee,
                    total_amount=total,
                    inventory_committed=True,
                    confirmed_at=placed + timedelta(minutes=5),
                    delivered_at=(placed + timedelta(days=3)) if st == Order.Status.DELIVERED else None,
                )
                Order.objects.filter(pk=order.pk).update(placed_at=placed)

                for p, v, qty, tax, lt in items_spec:
                    OrderItem.objects.create(
                        order=order,
                        product=p,
                        variant=v,
                        product_name=p.name,
                        product_slug=p.slug,
                        variant_name=v.name,
                        sku=v.sku,
                        hsn_code=p.hsn_code,
                        image_url=v.image_url,
                        unit_price=v.price,
                        quantity=qty,
                        tax_rate=p.tax_rate,
                        tax_amount=tax,
                        line_total=lt,
                    )
                Shipment.objects.create(
                    order=order,
                    carrier="BlueDart Express",
                    tracking_number=f"BD{8800120 + i}" if st in {Order.Status.SHIPPED, Order.Status.DELIVERED} else "",
                    status=Shipment.Status.DELIVERED if st == Order.Status.DELIVERED else (
                        Shipment.Status.IN_TRANSIT if st == Order.Status.SHIPPED else Shipment.Status.PENDING
                    ),
                )
                OrderStatusHistory.objects.create(
                    order=order, from_status="", to_status=st, note="Seeded sample order", actor=admin
                )
                if order.payment_method == Order.PaymentMethod.RAZORPAY:
                    Payment.objects.create(
                        order=order,
                        provider=Payment.Provider.RAZORPAY,
                        provider_order_id=f"order_seed_{1001 + i}",
                        provider_payment_id=f"pay_seed_{1001 + i}",
                        amount=total,
                        amount_paise=int(total * 100),
                        status=Payment.Status.CAPTURED,
                        method="upi" if i % 2 == 0 else "card",
                        is_simulated=True,
                        idempotency_key=f"seed_idem_{1001 + i}",
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded KORA store: {Category.objects.count()} categories, "
                f"{Product.objects.count()} products, {Coupon.objects.count()} coupons, "
                f"{Order.objects.count()} orders."
            )
        )
