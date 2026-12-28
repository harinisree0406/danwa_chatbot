import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .models import ChatSession
from .services import answer
from .vision import identify
from .voice import best_transcript

def get_session(session_id):
    return ChatSession.objects.get_or_create(session_id=session_id)[0]

@csrf_exempt
@require_POST
def chat(request):
    data = json.loads(request.body)
    session = get_session(data["session_id"])
    heard = best_transcript(data.get("alternatives") or [data["message"]])
    return JsonResponse({"reply": answer(session, heard), "heard": heard})

@csrf_exempt
@require_POST
def shop_image(request):
    session = get_session(request.POST["session_id"])
    try:
        shop, suggestions = identify(request.FILES["image"])
    except (KeyError, OSError):
        return JsonResponse({"reply": "I couldn't open that photo."})
    session.shop = shop
    session.save()
    if not shop:
        reply = ("Is it one of these?" if suggestions else
                 "I couldn't identify this shop. Include the signboard, or type its name.")
        return JsonResponse({"reply": reply, "suggestions": suggestions})
    menu = [{"name": i.name, "price": i.price, "veg": i.is_veg}
            for i in shop.menuitem_set.all()]
    return JsonResponse({"reply": "I found this shop.", "shop": {
        "name": shop.name, "category": shop.cuisine, "area": shop.area,
        "distance": shop.distance_km, "rating": shop.rating,
        "hours": f"{shop.opens} to {shop.closes}", "menu": menu}})