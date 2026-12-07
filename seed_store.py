from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from store.models import Category, Product


CATEGORIES = [
    {
        'name': 'Kitchen & Coffee',
        'slug': 'kitchen-coffee',
        'description': 'Hand-glazed stoneware and precision brewing essentials.',
    },
    {
        'name': 'Desk & Workspace',
        'slug': 'desk-workspace',
        'description': 'Warm hardwood, wool, and brass tools for deep focus.',
    },
    {
        'name': 'Carry & Travel',
        'slug': 'carry-travel',
        'description': 'Weather-resistant packs and insulated vessels built for daily miles.',
    },
    {
        'name': 'Audio & Home',
        'slug': 'audio-home',
        'description': 'Tactile home audio and calm ambient fragrance.',
    },
]

PRODUCTS = [
    {
        'category_slug': 'kitchen-coffee',
        'name': 'Stoneware Pour-Over Set',
        'slug': 'stoneware-pour-over-set',
        'sku': 'AN-KC-101',
        'short_description': 'Speckled ceramic dripper paired with a 600ml heat-retaining carafe.',
        'description': (
            'Thrown in small batches from high-fire stoneware, this two-piece pour-over set '
            'keeps extraction temperatures steady from bloom to final draw-down. Includes ribbed '
            'interior channels for even saturation and fits standard #02 paper filters.'
        ),
        'price': Decimal('58.00'),
        'stock': 18,
        'image_static_path': 'images/products/ceramic-pour-over.svg',
        'badge': 'Bestseller',
    },
    {
        'category_slug': 'kitchen-coffee',
        'name': 'Matte Steel Gooseneck Kettle',
        'slug': 'matte-steel-gooseneck-kettle',
        'sku': 'AN-KC-102',
        'short_description': 'Counterbalanced precision spout for controlled pour-over brewing.',
        'description': (
            'Crafted from 304 stainless steel with a matte charcoal finish and walnut lid finial. '
            'The narrow gooseneck spout delivers a steady, laminar pour ideal for manual coffee '
            'and loose-leaf tea. Compatible with gas, electric, and induction stovetops.'
        ),
        'price': Decimal('84.00'),
        'stock': 12,
        'image_static_path': 'images/products/gooseneck-kettle.svg',
        'badge': 'Staff Pick',
    },
    {
        'category_slug': 'kitchen-coffee',
        'name': 'Double-Wall Espresso Glasses (Pair)',
        'slug': 'double-wall-espresso-glasses',
        'sku': 'AN-KC-103',
        'short_description': 'Hand-blown borosilicate glasses that keep crema warm and fingers cool.',
        'description': (
            'Set of two 4.5 oz double-walled espresso and cortado glasses formed from durable '
            'borosilicate glass. Condensation-free exterior and dishwasher-safe construction.'
        ),
        'price': Decimal('34.00'),
        'stock': 24,
        'image_static_path': 'images/products/espresso-glasses.svg',
        'badge': '',
    },
    {
        'category_slug': 'desk-workspace',
        'name': 'Solid Walnut Monitor Stand',
        'slug': 'solid-walnut-monitor-stand',
        'sku': 'AN-DW-201',
        'short_description': 'Ergonomic desk shelf milled from sustainably harvested American walnut.',
        'description': (
            'Elevates your display by 4.2 inches to promote healthier posture while creating '
            'dedicated space underneath for a full-size keyboard, notebook, or audio interface. '
            'Finished in hand-rubbed natural tung oil with powder-coated steel legs.'
        ),
        'price': Decimal('118.00'),
        'stock': 9,
        'image_static_path': 'images/products/walnut-monitor-stand.svg',
        'badge': 'Popular',
    },
    {
        'category_slug': 'desk-workspace',
        'name': 'Brass & Anodized Desk Lamp',
        'slug': 'brass-anodized-desk-lamp',
        'sku': 'AN-DW-202',
        'short_description': 'Articulated task lamp with warm 2700K stepless dimming.',
        'description': (
            'Precision-machined aluminum shade paired with solid brass friction joints that hold '
            'their angle without visible springs. Includes a glare-free 95+ CRI LED bulb and a '
            'weighted base with braided textile cord.'
        ),
        'price': Decimal('135.00'),
        'stock': 4,
        'image_static_path': 'images/products/desk-lamp.svg',
        'badge': 'Low Stock',
    },
    {
        'category_slug': 'desk-workspace',
        'name': 'Merino Wool Desk Mat',
        'slug': 'merino-wool-desk-mat',
        'sku': 'AN-DW-203',
        'short_description': '3mm acoustic felt pad that frames your keyboard and mouse cleanly.',
        'description': (
            'Cut from dense German merino wool felt with a natural cork backing so it stays anchored '
            'on wood or glass desks. Dampens keystroke resonance and keeps wrists warm.'
        ),
        'price': Decimal('46.00'),
        'stock': 20,
        'image_static_path': 'images/products/wool-desk-mat.svg',
        'badge': '',
    },
    {
        'category_slug': 'carry-travel',
        'name': 'Waxed Canvas Daypack (22L)',
        'slug': 'waxed-canvas-daypack',
        'sku': 'AN-CT-301',
        'short_description': 'Water-repellent commuter pack with padded 16-inch laptop sleeve.',
        'description': (
            'Sewn from 18oz Martexin waxed canvas and vegetable-tanned bridle leather straps. '
            'Features a suspended laptop compartment, quick-access front pocket, and breathable '
            'quilted back panel.'
        ),
        'price': Decimal('142.00'),
        'stock': 14,
        'image_static_path': 'images/products/canvas-daypack.svg',
        'badge': 'New Arrival',
    },
    {
        'category_slug': 'carry-travel',
        'name': 'Insulated Trail Flask (24 oz)',
        'slug': 'insulated-trail-flask',
        'sku': 'AN-CT-302',
        'short_description': 'Vacuum-sealed bottle with wide-mouth cap and powder-coat grip.',
        'description': (
            'Keeps beverages cold for 24 hours or piping hot for 12 hours without metallic taste. '
            'Sized to fit standard backpack side pockets and car cup holders.'
        ),
        'price': Decimal('38.00'),
        'stock': 30,
        'image_static_path': 'images/products/trail-flask.svg',
        'badge': '',
    },
    {
        'category_slug': 'audio-home',
        'name': 'Walnut Bookshelf Speaker',
        'slug': 'walnut-bookshelf-speaker',
        'sku': 'AN-AH-401',
        'short_description': 'Compact active speaker with Bluetooth 5.3, AUX, and warm acoustic tuning.',
        'description': (
            'Housed in a real walnut-veneer cabinet with a 4-inch woven Kevlar woofer and silk dome '
            'tweeter. Delivers rich, balanced room-filling sound for studios and living rooms.'
        ),
        'price': Decimal('189.00'),
        'stock': 7,
        'image_static_path': 'images/products/bookshelf-speaker.svg',
        'badge': 'Studio Choice',
    },
    {
        'category_slug': 'audio-home',
        'name': 'Cedar & Bergamot Soy Candle',
        'slug': 'cedar-bergamot-soy-candle',
        'sku': 'AN-AH-402',
        'short_description': 'Hand-poured 9oz soy wax candle in reusable terracotta vessel.',
        'description': (
            'Blends Atlas cedarwood, crisp Calabrian bergamot, and dry vetiver with a clean-burning '
            'cotton wick for approximately 55 hours of burn time.'
        ),
        'price': Decimal('28.00'),
        'stock': 22,
        'image_static_path': 'images/products/cedar-candle.svg',
        'badge': '',
    },
]


class Command(BaseCommand):
    help = 'Seed initial categories, products, and a demo admin/customer account.'

    def handle(self, *args, **options):
        cat_map = {}
        for cat_data in CATEGORIES:
            category, _ = Category.objects.update_or_create(
                slug=cat_data['slug'],
                defaults={
                    'name': cat_data['name'],
                    'description': cat_data['description'],
                },
            )
            cat_map[cat_data['slug']] = category

        for prod_data in PRODUCTS:
            category = cat_map[prod_data['category_slug']]
            Product.objects.update_or_create(
                slug=prod_data['slug'],
                defaults={
                    'category': category,
                    'name': prod_data['name'],
                    'sku': prod_data['sku'],
                    'short_description': prod_data['short_description'],
                    'description': prod_data['description'],
                    'price': prod_data['price'],
                    'stock': prod_data['stock'],
                    'image_static_path': prod_data['image_static_path'],
                    'badge': prod_data['badge'],
                    'is_active': True,
                },
            )

        if not User.objects.filter(username='demo').exists():
            User.objects.create_user(
                username='demo',
                email='demo@ateliernorth.local',
                password='DemoUser123!',
                first_name='Alex',
                last_name='Mercer',
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {Category.objects.count()} categories and {Product.objects.count()} products.'
            )
        )
