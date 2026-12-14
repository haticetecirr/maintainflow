from django import forms
from django.conf import settings

from .models import Equipment, User, WorkOrder


class DateInput(forms.DateInput):
    input_type = "date"

    def __init__(self, **kwargs):
        super().__init__(format="%Y-%m-%d", **kwargs)


class FaultReportForm(forms.ModelForm):
    class Meta:
        model = WorkOrder
        fields = ["equipment", "title", "description", "production_impact", "photo"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "Ne oldu? Ne zaman başladı? Ses, koku, hata kodu..."}),
            "title": forms.TextInput(attrs={"placeholder": "Örn. Mil motorundan anormal ses"}),
            "production_impact": forms.RadioSelect,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["equipment"].empty_label = "Makine seçin"
        self.fields["equipment"].queryset = Equipment.objects.order_by("code")
        self.fields["photo"].help_text = f"İsteğe bağlı. JPG/PNG, en fazla {settings.MAX_PHOTO_MB} MB."
        self.fields["photo"].widget.attrs["accept"] = "image/jpeg,image/png"

    def clean_photo(self):
        """Boyutu, uzantıyı ve dosyanın gerçek içeriğini (Pillow ile okunan biçim) kontrol eder."""
        photo = self.cleaned_data.get("photo")
        if not photo:
            return photo
        if photo.size > settings.MAX_PHOTO_MB * 1024 * 1024:
            raise forms.ValidationError(f"Fotoğraf en fazla {settings.MAX_PHOTO_MB} MB olabilir.")
        # ImageField dosyayı Pillow ile açtığında biçimi photo.image.format içine yazar.
        image_format = getattr(getattr(photo, "image", None), "format", None)
        extension = photo.name.rsplit(".", 1)[-1].lower() if "." in photo.name else ""
        allowed = settings.ALLOWED_PHOTO_FORMATS
        if image_format not in allowed or extension not in allowed[image_format]:
            raise forms.ValidationError("Yalnızca JPG veya PNG fotoğraf yüklenebilir.")
        return photo


class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = [
            "code", "name", "category", "location",
            "service_interval_days", "last_service_date", "next_service_date",
        ]
        widgets = {"last_service_date": DateInput(), "next_service_date": DateInput()}
        help_texts = {"next_service_date": "Boş bırakılırsa son bakım tarihi + bakım aralığı olarak hesaplanır."}


class AssignForm(forms.Form):
    technician = forms.ModelChoiceField(
        label="Teknisyen",
        queryset=User.objects.filter(role=User.Role.TECHNICIAN, is_active=True).order_by("first_name"),
    )
    priority = forms.TypedChoiceField(label="Öncelik", choices=WorkOrder.Priority.choices, coerce=int)
    due_date = forms.DateField(
        label="Hedef tarih", required=False, widget=DateInput(),
        help_text="Boş bırakılırsa önceliğe göre hesaplanır.",
    )
    note = forms.CharField(label="Not", required=False, widget=forms.TextInput)


class PriorityForm(forms.Form):
    priority = forms.TypedChoiceField(label="Yeni öncelik", choices=WorkOrder.Priority.choices, coerce=int)
    note = forms.CharField(label="Gerekçe", required=False)


class NoteForm(forms.Form):
    note = forms.CharField(label="Not", required=False, widget=forms.Textarea(attrs={"rows": 2}))


class TechnicianReportForm(forms.ModelForm):
    class Meta:
        model = WorkOrder
        fields = ["findings", "actions_taken", "completion_notes"]
        widgets = {
            "findings": forms.Textarea(attrs={"rows": 3, "placeholder": "Muayenede ne tespit edildi?"}),
            "actions_taken": forms.Textarea(attrs={"rows": 3, "placeholder": "Hangi işlemler yapıldı?"}),
            "completion_notes": forms.Textarea(attrs={"rows": 2, "placeholder": "Makine teslim durumu, öneriler..."}),
        }


class PartForm(forms.Form):
    name = forms.CharField(label="Parça adı / kodu", max_length=120)
    quantity = forms.IntegerField(label="Adet", min_value=1, initial=1)
