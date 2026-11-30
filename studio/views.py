import logging

from django.conf import settings
from django.db import DatabaseError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from .forms import HideForm, RecoverForm
from .media import hide_message, recover_message
from .metadata import save_metadata

logger = logging.getLogger(__name__)


def page(request, mode, status=200, **context):
    return render(request, "studio/home.html", {
        "mode": mode,
        "demo_mode": settings.DEMO_MODE,
        **context,
    }, status=status)


def wants_json(request):
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def problem(request, mode, message, status=400):
    if wants_json(request):
        return JsonResponse({"error": message}, status=status)
    return page(request, mode, status, error=message)


@require_GET
@never_cache
def home(request):
    mode = "recover" if request.GET.get("mode") == "recover" else "hide"
    return page(request, mode)


@require_POST
@never_cache
def hide(request):
    form = HideForm(request.POST, request.FILES)
    if not form.is_valid():
        return problem(request, "hide", next(iter(form.errors.values()))[0])

    data = form.cleaned_data
    try:
        kind, output = hide_message(data["media"].read(), data["message"], data["password"])
    except ValueError as error:
        return problem(request, "hide", str(error))

    receipt = None
    if not settings.DEMO_MODE:
        try:
            receipt = save_metadata(kind, len(data["message"].encode("utf-8")), output)
        except DatabaseError:
            logger.exception("Could not save encrypted embed metadata.")
            return problem(request, "hide", "The project database is unavailable. Try again later.", 503)

    content_type = "image/png" if kind == "png" else "audio/wav"
    response = HttpResponse(output, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="stego-message.{kind}"'
    if receipt:
        response["X-Receipt-ID"] = str(receipt)
    return response


@require_POST
@never_cache
def recover(request):
    form = RecoverForm(request.POST, request.FILES)
    if not form.is_valid():
        return problem(request, "recover", next(iter(form.errors.values()))[0])

    data = form.cleaned_data
    try:
        message = recover_message(data["media"].read(), data["password"])
    except ValueError as error:
        return problem(request, "recover", str(error))

    if wants_json(request):
        return JsonResponse({"message": message})
    return page(request, "recover", recovered_message=message)
