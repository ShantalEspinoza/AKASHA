from django import forms

from .models import ReviewEvent
from .parser import MAX_FILE_BYTES


class UploadForm(forms.Form):
    document = forms.FileField(
        label="Programa académico en Word",
        help_text="DOCX de hasta 2 MB, con etiquetas reconocibles. Los archivos originales no se guardan.",
        widget=forms.ClearableFileInput(attrs={"accept": ".docx"}),
    )
    fallback_code = forms.CharField(
        label="Código (opcional)", max_length=30, required=False,
        help_text="Solo si no aparece en el documento.",
    )
    fallback_title = forms.CharField(
        label="Asignatura (opcional)", max_length=180, required=False,
        help_text="Solo si no aparece en el documento.",
    )

    def clean_document(self):
        file = self.cleaned_data["document"]
        if not file.name.lower().endswith(".docx"):
            raise forms.ValidationError("Selecciona un archivo .docx (Word).")
        if file.size > MAX_FILE_BYTES or file.size == 0:
            raise forms.ValidationError("El archivo debe tener como máximo 2 MB.")
        return file


class CourseDataForm(forms.Form):
    general_objective = forms.CharField(
        label="Objetivo general", max_length=5000, required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
    )
    units_text = forms.CharField(
        label="Unidades", max_length=15_000, required=False,
        help_text="Una unidad por línea. Hasta 30 unidades de 500 caracteres cada una.",
        widget=forms.Textarea(attrs={"rows": 7}),
    )
    bibliography = forms.CharField(
        label="Bibliografía", max_length=5000, required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    def __init__(self, *args, academic_data=None, **kwargs):
        if academic_data is not None and not args and "initial" not in kwargs:
            kwargs["initial"] = {
                "general_objective": academic_data.get("general_objective", ""),
                "units_text": "\n".join(academic_data.get("units", [])),
                "bibliography": academic_data.get("bibliography", ""),
            }
        super().__init__(*args, **kwargs)

    def clean_units_text(self):
        raw = self.cleaned_data["units_text"]
        units = [line.strip() for line in raw.splitlines() if line.strip()]
        if len(units) > 30:
            raise forms.ValidationError("La demostración admite hasta 30 unidades.")
        if any(len(unit) > 500 for unit in units):
            raise forms.ValidationError("Cada unidad debe contener 500 caracteres como máximo.")
        return units

    def academic_data(self) -> dict:
        return {
            "general_objective": self.cleaned_data["general_objective"].strip(),
            "units": self.cleaned_data["units_text"],
            "bibliography": self.cleaned_data["bibliography"].strip(),
        }


class ReviewForm(forms.Form):
    decision = forms.ChoiceField(label="Resultado", choices=ReviewEvent.Decision.choices)
    note = forms.CharField(
        label="Observaciones", max_length=1000, required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    def clean(self):
        values = super().clean()
        if values.get("decision") == ReviewEvent.Decision.OBSERVED and not values.get("note", "").strip():
            self.add_error("note", "Describe qué debe corregirse.")
        return values
