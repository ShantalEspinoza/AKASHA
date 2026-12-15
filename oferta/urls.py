from django.urls import path

from . import views, workflow_views, room_views, staff_views, validation_views

urlpatterns = [
    path("validacion/", validation_views.validation, name="offer_validation"),
    path("validacion/indicadores.csv", validation_views.validation_csv, name="offer_validation_csv"),
    path("docentes/", staff_views.staff, name="offer_staff"),
    path("docentes/<int:instructor_id>/disponibilidad/", staff_views.add_availability, name="offer_staff_availability"),
    path("docentes/disponibilidades/<int:entry_id>/retirar/", staff_views.cancel_availability, name="offer_staff_availability_cancel"),
    path("docentes/<int:instructor_id>/desactivar/", staff_views.deactivate_staff, name="offer_staff_deactivate"),
    path("cargas/<int:pk>/evaluaciones/<int:assessment_id>/aulas/<int:slot_id>/docente/", staff_views.assign_staff, name="offer_staff_assign"),
    path("cargas/<int:pk>/evaluaciones/<int:assessment_id>/aulas/<int:slot_id>/docente/<int:assignment_id>/retirar/", staff_views.unassign_staff, name="offer_staff_unassign"),
    path("aulas/", room_views.rooms, name="offer_rooms"),
    path("aulas/<int:room_id>/desactivar/", room_views.deactivate_room, name="offer_deactivate_room"),
    path("cargas/<int:pk>/evaluaciones/<int:assessment_id>/aulas/", room_views.room_plan, name="offer_room_plan"),
    path("cargas/<int:pk>/evaluaciones/<int:assessment_id>/aulas.csv", room_views.plan_csv, name="offer_room_plan_csv"),
    path("cargas/<int:pk>/evaluaciones/<int:assessment_id>/aulas/<int:slot_id>/retirar/", room_views.cancel_slot, name="offer_cancel_slot"),
    path("politica/", workflow_views.policy, name="offer_policy"),
    path("cargas/<int:pk>/flujo/", workflow_views.workflow, name="offer_workflow"),
    path("cargas/<int:pk>/decisiones.csv", workflow_views.decision_report, name="offer_decision_report"),
    path("cargas/<int:pk>/evaluaciones/<int:assessment_id>/", workflow_views.evaluation, name="offer_evaluation"),
    path("cargas/<int:pk>/evaluaciones/<int:assessment_id>/evidencias/", workflow_views.add_evidence, name="offer_add_evidence"),
    path("cargas/<int:pk>/evaluaciones/<int:assessment_id>/evidencias/<int:evidence_id>/verificar/", workflow_views.verify_evidence, name="offer_verify_evidence"),
    path("cargas/<int:pk>/evaluaciones/<int:assessment_id>/decidir/", workflow_views.decide, name="offer_decide"),
    path("", views.index, name="offer_index"),
    path("cargas/<int:pk>/", views.detail, name="offer_detail"),
    path("cargas/<int:pk>/resumen.csv", views.report, name="offer_report"),
    path("cargas/<int:pk>/comparar/", views.compare, name="offer_compare"),
    path("cargas/<int:pk>/simular/", views.scenario, name="offer_scenario"),
    path("cargas/<int:pk>/feedback/", views.feedback, name="offer_feedback"),
]
