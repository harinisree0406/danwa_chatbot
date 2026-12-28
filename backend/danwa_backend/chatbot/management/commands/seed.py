from django.core.management.base import BaseCommand
from chatbot.models import Shop, MenuItem

# * marks non-veg
MENUS = {
 "South Indian": "Idli:40;Masala Dosa:70;Ghee Roast:90;Pongal:60;Medu Vada:35;Veg Meals:120;Filter Coffee:30;Chicken Biryani:180*",
 "Chettinad": "Chettinad Chicken:220*;Mutton Chukka:280*;Pepper Chicken:200*;Kothu Parotta:130*;Parotta:25;Egg Curry:110*;Veg Meals:140;Jigarthanda:80",
 "Biryani": "Chicken Biryani:200*;Mutton Biryani:300*;Egg Biryani:150*;Veg Biryani:140;Chicken 65:170*;Raita:30;Bread Halwa:60;Lime Soda:40",
 "North Indian": "Paneer Butter Masala:180;Butter Kulcha:50;Butter Naan:45;Dal Makhani:160;Jeera Rice:120;Butter Chicken:260*;Tandoori Chicken:280*;Sweet Lassi:70",
 "Chinese": "Veg Fried Rice:130;Chicken Fried Rice:160*;Veg Noodles:120;Chicken Noodles:150*;Gobi Manchurian:130;Chilli Chicken:190*;Spring Roll:110;Sweet Corn Soup:80",
 "Fast Food": "Veg Burger:90;Chicken Burger:130*;Margherita Pizza:180;Chicken Pizza:260*;French Fries:90;Paneer Wrap:120;Chicken Wrap:140*;Cold Coffee:90",
 "Cafe": "Cappuccino:110;Cold Coffee:120;Veg Sandwich:100;Chicken Sandwich:140*;Brownie:90;French Fries:100;Masala Tea:40;Pasta:170",
 "Seafood": "Fish Fry:180*;Fish Curry Meals:220*;Prawn Masala:280*;Nethili Fry:160*;Crab Gravy:320*;Fish Biryani:240*;Veg Meals:130;Lime Soda:40",
 "Bakery": "Chocolate Cake:450;Black Forest Cake:500;Egg Puff:25*;Veg Puff:20;Chicken Puff:35*;Brownie:80;Bun:15;Rose Milk:40",
}

# name, cuisine, area, km, rating, opens, closes
SHOPS = """Annapoorna Mess,South Indian,Velachery,1.2,4.3,07:00,22:00
Marina Cake House,Bakery,Adyar,2.5,4.4,09:00,22:00
Spice Route,North Indian,Medavakkam,3.1,4.2,11:00,23:00
Kaveri Tiffin Centre,South Indian,Adyar,2.8,4.1,06:30,21:30
Malligai Bhavan,South Indian,T Nagar,6.0,4.5,07:00,22:30
Sangam Veg Delight,South Indian,Mylapore,6.4,4.0,07:00,21:00
Tulasi Pure Veg,South Indian,Guindy,3.4,4.2,07:30,22:00
Amudham Cafe,South Indian,Tambaram,9.2,3.9,06:00,21:00
Nila Mess,South Indian,Pallikaranai,2.2,4.1,08:00,22:00
Pepper Mill,Chettinad,Velachery,1.6,4.4,11:30,23:00
Virundhu Restaurant,Chettinad,Anna Nagar,12.5,4.3,11:00,23:00
Ponni Kitchen,Chettinad,Porur,11.0,4.0,11:00,22:30
Nawab Biryani House,Biryani,Velachery,1.9,4.5,11:00,23:30
Zaika Biryani Point,Biryani,Guindy,3.9,4.1,11:00,23:00
Rumali Darbar,Biryani,T Nagar,5.8,4.2,12:00,23:30
Punjab Rasoi,North Indian,Adyar,3.0,4.3,11:00,23:00
Haveli Dhaba,North Indian,Thoraipakkam,5.1,4.0,12:00,23:30
Saffron Court,North Indian,Nungambakkam,9.0,4.6,12:00,23:00
Dragon Wok,Chinese,Velachery,1.4,4.0,11:00,22:30
Bamboo Bowl,Chinese,Adyar,2.9,4.2,11:30,22:30
Lotus Garden,Chinese,Anna Nagar,12.8,4.1,11:00,23:00
Crunchy Corner,Fast Food,Medavakkam,3.3,3.9,10:00,23:00
Cheesy Slice,Fast Food,Sholinganallur,7.5,4.1,11:00,23:30
Urban Bites,Fast Food,Thoraipakkam,5.3,4.0,10:00,22:00
Mocha Mandram,Cafe,Besant Nagar,4.6,4.5,09:00,23:00
Brew Nest,Cafe,Nungambakkam,9.3,4.3,08:00,22:00
Harbour Catch,Seafood,Thiruvanmiyur,4.2,4.4,11:30,22:30"""

class Command(BaseCommand):
    def handle(self, *args, **options):
        for n, line in enumerate(SHOPS.splitlines(), 1):
            name, cuisine, area, km, rating, opens, closes = line.split(",")
            shop, _ = Shop.objects.update_or_create(name=name, defaults={
                "category": "bakery" if cuisine == "Bakery" else "restaurant",
                "cuisine": cuisine, "area": area, "distance_km": float(km),
                "rating": float(rating), "opens": opens, "closes": closes,
                "address": f"{n}, Sample Street, {area}, Chennai",
                "phone": f"+91 00000 000{n:02d}", "delivery": n % 4 != 0})
            for entry in MENUS[cuisine].split(";"):
                item, price = entry.split(":")
                MenuItem.objects.update_or_create(shop=shop, name=item, defaults={
                    "price": int(price.rstrip("*")) + (n % 3) * 5,
                    "is_veg": not price.endswith("*")})
        self.stdout.write(f"{Shop.objects.count()} shops ready")