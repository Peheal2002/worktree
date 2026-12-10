from django import forms

from estoque.models import Evento


class CompraForm(forms.Form):
    evento = forms.ModelChoiceField(queryset=Evento.objects.none(), widget=forms.HiddenInput)
    cliente_nome = forms.CharField(max_length=150, label="Nome completo")
    email = forms.EmailField(label="E-mail")
    quantidade = forms.IntegerField(min_value=1, label="Quantidade")
    forcar_recusa = forms.BooleanField(
        required=False, label="Simular pagamento recusado (demonstração)"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from django.utils import timezone

        self.fields["evento"].queryset = Evento.objects.filter(
            status="ABERTO",
            data_hora__gt=timezone.now(),
            ingressos_disponiveis__gt=0,
        )
