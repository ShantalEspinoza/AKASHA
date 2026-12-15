from django import forms

from .models import ComentarioPiloto, AulaOferta, GrupoOferta


class OfferUploadForm(forms.Form):
    document = forms.FileField(label="Archivo CSV de oferta académica", help_text="UTF-8 · máximo 256 KiB · solo información agregada.")

    def clean_document(self):
        document = self.cleaned_data["document"]
        if document.size > 256 * 1024:
            raise forms.ValidationError("Archivo demasiado grande (máximo 256 KiB).")
        if not document.name.lower().endswith(".csv"):
            raise forms.ValidationError("Selecciona un archivo .csv.")
        return document


class AssessmentForm(forms.Form):
    REVIEW_CHOICES = [
        ("pending", "Pendiente de comprobar"),
        ("reviewed", "Revisado por el evaluador (declaración, sin evidencia adjunta)"),
        ("conflict", "Se identificó una restricción"),
    ]
    schedule_review = forms.ChoiceField(label="Compatibilidad de horarios", choices=REVIEW_CHOICES,
                                        required=False, initial="pending")
    contract_review = forms.ChoiceField(label="Contratos y obligaciones docentes", choices=REVIEW_CHOICES,
                                        required=False, initial="pending")
    academic_review = forms.ChoiceField(label="Continuidad y condiciones académicas", choices=REVIEW_CHOICES,
                                        required=False, initial="pending")
    infrastructure_review = forms.ChoiceField(
        label="Aulas e infraestructura", choices=REVIEW_CHOICES,
        required=False, initial="pending",
    )
    retained_groups = forms.MultipleChoiceField(label="Grupos que permanecerían abiertos", widget=forms.CheckboxSelectMultiple)
    explanation = forms.CharField(
        label="Qué condiciones deben verificarse antes de decidir",
        required=False,
        max_length=800,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Ej.: compatibilidad de horarios, grupos de egreso, contratos docentes..."}),
    )

    def __init__(self, *args, groups=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["retained_groups"].choices = [(str(g.pk), f"Grupo {g.section} · {g.students}/{g.capacity} inscritos/capacidad · Bs {g.teaching_cost_bs}") for g in groups]
        if not self.is_bound:
            self.initial["retained_groups"] = [str(g.pk) for g in groups]


class PilotFeedbackForm(forms.ModelForm):
    class Meta:
        model = ComentarioPiloto
        fields = ("helpfulness", "observation")
        labels = {
            "helpfulness": "¿Qué tan útil fue esta comparación para tu tarea?",
            "observation": "¿Qué dato o restricción hace falta para confiar en ella? (opcional)",
        }
        widgets = {
            "helpfulness": forms.Select(choices=[("", "Selecciona una valoración")] + [(n, f"{n} / 5") for n in range(1, 6)]),
            "observation": forms.Textarea(attrs={"rows": 3, "placeholder": "Describe una dificultad real del uso de la herramienta."}),
        }


class PoliticaOfertaForm(forms.Form):
    low_occupancy_pct = forms.IntegerField(
        label="Ocupación baja: umbral de observación (%)", min_value=0, max_value=99
    )
    high_occupancy_pct = forms.IntegerField(
        label="Ocupación alta: umbral para revisión especial (%)", min_value=1, max_value=100
    )

    def clean(self):
        cleaned = super().clean()
        low, high = cleaned.get("low_occupancy_pct"), cleaned.get("high_occupancy_pct")
        if low is not None and high is not None and low >= high:
            raise forms.ValidationError("El umbral bajo debe ser menor que el alto.")
        return cleaned


class EvidenciaOfertaForm(forms.Form):
    category = forms.ChoiceField(label="Restricción que respalda", choices=[
        ("horarios", "Horarios"), ("contratos", "Disponibilidad/contratos docentes"),
        ("continuidad", "Continuidad académica"), ("infraestructura", "Aulas e infraestructura"),
    ])
    reference = forms.CharField(
        label="Identificador de la fuente interna", max_length=140, min_length=3,
        widget=forms.TextInput(attrs={"placeholder": "Ej.: acta-CD-2027-004"})
    )
    description = forms.CharField(
        label="Qué demuestra la referencia", max_length=800, min_length=20,
        widget=forms.Textarea(attrs={"rows": 3})
    )


class DecisionOfertaForm(forms.Form):
    result = forms.ChoiceField(label="Decisión del coordinador", choices=[
        ("revisar", "Continuar revisión"),
        ("ajustar", "Solicitar ajustes"),
        ("descartar", "Descartar hipótesis"),
        ("preliminar", "Validar preliminarmente para planificación"),
    ])
    justification = forms.CharField(
        label="Fundamento de la decisión", min_length=30, max_length=1500,
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Criterios, restricciones y acciones pendientes..."})
    )


class AulaOfertaForm(forms.Form):
    code = forms.RegexField(
        label="Código del aula", regex=r"^[A-Za-z0-9][A-Za-z0-9_.-]{1,23}$", max_length=24,
        error_messages={"invalid": "Usa 2–24 caracteres: letras, números, punto, guion o guion bajo."},
        widget=forms.TextInput(attrs={"placeholder": "Ej.: B204"}),
    )
    description = forms.CharField(label="Descripción opcional", max_length=120, required=False)
    capacity = forms.IntegerField(label="Capacidad declarada", min_value=1, max_value=10000)

    def clean_code(self):
        return self.cleaned_data["code"].strip().upper()


class PropuestaAulaForm(forms.Form):
    group = forms.ModelChoiceField(label="Grupo", queryset=GrupoOferta.objects.none())
    room = forms.ModelChoiceField(label="Aula propuesta", queryset=AulaOferta.objects.none())
    weekday = forms.ChoiceField(label="Día", choices=[])
    start_time = forms.TimeField(
        label="Desde", input_formats=["%H:%M", "%H:%M:%S"],
        widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
    )
    end_time = forms.TimeField(
        label="Hasta", input_formats=["%H:%M", "%H:%M:%S"],
        widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
    )

    def __init__(self, *args, assessment, institution, **kwargs):
        from .models import AsignacionAulaOferta, AulaOferta, GrupoOferta
        super().__init__(*args, **kwargs)
        self.fields["weekday"].choices = AsignacionAulaOferta.Dia.choices
        self.fields["group"].queryset = GrupoOferta.objects.filter(
            snapshot=assessment.snapshot, id__in=assessment.retained_group_ids or [],
        ).order_by("section", "pk")
        self.fields["group"].label_from_instance = lambda g: f"{g.subject_code} · {g.section} ({g.students} inscritos)"
        self.fields["room"].queryset = AulaOferta.objects.filter(institution=institution, active=True).order_by("code")

    def clean(self):
        values = super().clean()
        start, end = values.get("start_time"), values.get("end_time")
        if start and end and start >= end:
            self.add_error("end_time", "Debe ser posterior a la hora de inicio.")
        room, group = values.get("room"), values.get("group")
        if room and group and room.capacity < group.students:
            self.add_error("room", "El aula tiene menos plazas que estudiantes inscritos.")
        return values


class RecursoDocenteForm(forms.Form):
    code = forms.RegexField(
        label="Código interno del recurso docente", regex=r"^[A-Za-z0-9][A-Za-z0-9_.-]{1,23}$",
        max_length=24, widget=forms.TextInput(attrs={"placeholder": "Ej.: DOC-015"}),
        error_messages={"invalid": "Usa 2–24 caracteres: letras, números, punto o guiones."},
    )

    def clean_code(self):
        return self.cleaned_data["code"].strip().upper()


class DisponibilidadDocenteForm(forms.Form):
    period = forms.RegexField(label="Periodo académico", regex=r"^[A-Za-z0-9][A-Za-z0-9_.-]{1,31}$", max_length=32,
                              widget=forms.TextInput(attrs={"placeholder": "Ej.: 2027-1"}),
                              error_messages={"invalid": "Indica un código de periodo de 2 a 32 caracteres, sin espacios."})
    weekday = forms.ChoiceField(label="Día", choices=[])
    start_time = forms.TimeField(label="Desde", input_formats=["%H:%M", "%H:%M:%S"],
                                 widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"}))
    end_time = forms.TimeField(label="Hasta", input_formats=["%H:%M", "%H:%M:%S"],
                               widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"}))

    def __init__(self, *args, **kwargs):
        from .models import AsignacionAulaOferta
        super().__init__(*args, **kwargs)
        self.fields["weekday"].choices = AsignacionAulaOferta.Dia.choices

    def clean(self):
        data = super().clean()
        if data.get("start_time") and data.get("end_time") and data["start_time"] >= data["end_time"]:
            self.add_error("end_time", "La hora final debe ser posterior a la inicial.")
        return data
