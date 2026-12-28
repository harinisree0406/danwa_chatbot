import re
from difflib import SequenceMatcher
from .models import Shop, MenuItem, CartItem
from .nlp import understand

HELP = "I can find shops, show menus, check prices and manage your cart."

def menu_text(items):
    rows = items.order_by("shop__distance_km", "id")[:12]
    return "\n".join(
        f"• {i.name}: ₹{i.price} ({'veg' if i.is_veg else 'non-veg'}), {i.shop.name}"
        for i in rows) or "No matching items found."

def cart_text(session):
    rows = CartItem.objects.filter(session=session).select_related("item")
    if not rows:
        return "Your cart is empty."
    lines = [f"• {r.quantity} × {r.item.name} = ₹{r.quantity * r.item.price}" for r in rows]
    total = sum(r.quantity * r.item.price for r in rows)
    return "\n".join(lines) + f"\nTotal: ₹{total}"

def answer(session, text):
    shops = list(Shop.objects.order_by("distance_km"))
    items = MenuItem.objects.select_related("shop")
    info = understand(text, [s.name for s in shops],
                      list(items.values_list("name", flat=True).distinct()))
    intent = info["intent"]

    if info["shop"]:
        session.shop = next(s for s in shops if s.name == info["shop"])
        session.save()

    s = session.shop
    if s and re.search(r"\b(timings?|hours|open|address|phone|contact|rating|details)\b",
                       text.lower()):
        return (f"{s.name}\nCuisine: {s.cuisine}\nRating: {s.rating}\n"
                f"Hours: {s.opens} to {s.closes}\nAddress: {s.address}\n"
                f"Phone: {s.phone}\nDelivery: {'Yes' if s.delivery else 'No'}")

    if intent == "greeting": return "Hi! Welcome to Danwa. " + HELP
    if intent == "help": return HELP
    if intent == "thanks": return "You're welcome!"
    if intent == "goodbye": return "Bye! See you soon."
    if intent == "view_cart": return cart_text(session)
    if intent == "clear_cart":
        CartItem.objects.filter(session=session).delete()
        return "Your cart is now empty."
    if intent == "find_shops":
        found = shops
        for field in ("category", "cuisine", "area"):
            picked = [x for x in found if getattr(x, field).lower() in text.lower()]
            found = picked or found
        return "Shops near you:\n" + "\n".join(
            f"• {x.name}, {x.area} ({x.distance_km} km)" for x in found[:10])

    if intent == "menu":
        if not session.shop and info["veg"] is None and not info["max_price"]:
            return "Which shop? Say 'find shops' to see the list."
        result = items
        if session.shop: result = result.filter(shop=session.shop)
        if info["veg"] is not None: result = result.filter(is_veg=info["veg"])
        if info["max_price"]: result = result.filter(price__lte=info["max_price"])
        return menu_text(result)

    if intent in ("price", "add_to_cart"):
        if not info["item"]:
            return "Which dish? Please use the name shown in the menu."
        matches = items.filter(name=info["item"])
        if session.shop and matches.filter(shop=session.shop):
            matches = matches.filter(shop=session.shop)
        if intent == "price":
            return menu_text(matches)
        if len(matches) > 1:
            return "Which shop?\n" + menu_text(matches)
        row, _ = CartItem.objects.get_or_create(session=session, item=matches[0])
        row.quantity += info["quantity"]
        row.save()
        session.shop = matches[0].shop
        session.save()
        return f"Added {info['quantity']} × {matches[0].name}.\n{cart_text(session)}"

    return "Sorry, I didn't understand that. " + HELP

def identify_shop(session, ocr_text):
    words = ocr_text.lower().split()
    for shop in Shop.objects.all():
        parts = shop.name.lower().split()
        score = sum(max((SequenceMatcher(None, p, w).ratio() for w in words), default=0)
                    for p in parts) / len(parts)
        if score >= 0.8:
            session.shop = shop
            session.save()
            menu = menu_text(shop.menuitem_set.select_related("shop"))
            return f"This looks like {shop.name}.\n{menu}"
    return "I couldn't identify the shop. Please type its name."