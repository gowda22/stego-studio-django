from django import forms

from .crypto import MAX_MESSAGE_BYTES
from .media import MAX_FILE_BYTES


class RecoverForm(forms.Form):
    media = forms.FileField()
    password = forms.CharField(min_length=12, max_length=128, strip=False)

    def clean_media(self):
        media = self.cleaned_data["media"]
        if media.size > MAX_FILE_BYTES:
            raise forms.ValidationError("Choose a file no larger than 4 MB.")
        return media


class HideForm(RecoverForm):
    message = forms.CharField(strip=False)

    def clean_message(self):
        # A browser may send textarea line breaks as CRLF.
        message = self.cleaned_data["message"].replace("\r\n", "\n")
        if not message.strip():
            raise forms.ValidationError("Enter a message to hide.")
        if len(message.encode("utf-8")) > MAX_MESSAGE_BYTES:
            raise forms.ValidationError("Keep the message within 8,192 bytes.")
        return message
