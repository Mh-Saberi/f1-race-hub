from django.views.generic import TemplateView

from racing.models import Race, Team


class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        latest = (
            Race.objects.filter(results__isnull=False).distinct().order_by("-date").first()
        )
        context["latest_race"] = latest
        context["latest_results"] = (
            latest.results.select_related("driver", "team").order_by("position")[:10]
            if latest
            else []
        )
        context["teams"] = Team.objects.all()[:6]
        return context