from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Case, Value, When, BooleanField
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import render, redirect
from django.urls import reverse_lazy, reverse
from django.views import View
from django.views.generic import CreateView, UpdateView, DeleteView, ListView, DetailView

from home.forms import WorkerUpdateForm
from home.models import Task, Worker


def visible_tasks(user):
    """Staff manage all tasks; workers see only their own assignments."""
    queryset = Task.objects.select_related("task_type").prefetch_related("assignees")
    if not user.is_authenticated:
        return queryset.none()
    return queryset if user.is_staff else queryset.filter(assignees=user)


def visible_workers(user):
    queryset = Worker.objects.select_related("position")
    if not user.is_authenticated:
        return queryset.none()
    return queryset if user.is_staff else queryset.filter(pk=user.pk)


def with_priority_filter(queryset, params):
    allowed = {str(value).lower(): value for value in Task.Priority.values}
    priorities = [allowed[p.lower()] for p in params.getlist("priority")
                  if p.lower() in allowed]
    return queryset.filter(priority__in=priorities) if priorities else queryset


@login_required
def index(request):
    return render(request, "pages/dashboard.html", {
        "tasks": with_priority_filter(visible_tasks(request.user), request.GET),
        "workers": visible_workers(request.user),
    })


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff


class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = "pages/task_list.html"
    context_object_name = "tasks"

    def get_queryset(self):
        queryset = with_priority_filter(visible_tasks(self.request.user), self.request.GET)
        search = self.request.GET.get("search", "")
        status = self.request.GET.get("status", "")
        if search:
            queryset = queryset.filter(name__icontains=search)
        if status in ("completed", "in_progress", "pending"):
            queryset = queryset.filter(is_completed=(status == "completed"))
        return queryset


TASK_FIELDS = ["name", "description", "deadline", "is_completed", "priority", "task_type", "assignees"]


class TaskCreateView(StaffRequiredMixin, CreateView):
    model = Task
    fields = TASK_FIELDS
    template_name = "pages/task_form.html"
    success_url = reverse_lazy("home-app:task-list")


class TaskUpdateView(StaffRequiredMixin, UpdateView):
    model = Task
    fields = TASK_FIELDS
    template_name = "pages/task_form.html"
    success_url = reverse_lazy("home-app:task-list")


class TaskDeleteView(StaffRequiredMixin, DeleteView):
    model = Task
    template_name = "pages/task_confirm_delete.html"
    success_url = reverse_lazy("home-app:task-list")


class TaskDetailView(LoginRequiredMixin, DetailView):
    model = Task
    template_name = "pages/task_detail.html"
    context_object_name = "task"

    def get_queryset(self):
        return visible_tasks(self.request.user)


class WorkerDetailView(LoginRequiredMixin, DetailView):
    model = Worker
    template_name = "pages/worker_detail.html"
    context_object_name = "worker"

    def get_queryset(self):
        return visible_workers(self.request.user).prefetch_related("tasks")


class TaskToggleStatusView(LoginRequiredMixin, View):
    def post(self, request, pk):
        # Toggle in one UPDATE after object-level authorization.
        updated = visible_tasks(request.user).filter(pk=pk).update(is_completed=Case(
            When(is_completed=True, then=Value(False)),
            default=Value(True), output_field=BooleanField(),
        ))
        if not updated:
            raise Http404
        return HttpResponseRedirect(reverse("home-app:task-detail", args=[pk]))


@login_required
def workers_list(request):
    return render(request, "pages/workers_list.html", {
        "workers": visible_workers(request.user),
    })


@login_required
def worker_update(request):
    worker = request.user
    if request.method == "POST":
        form = WorkerUpdateForm(request.POST, instance=worker)
        if form.is_valid():
            form.save()
            return redirect("home-app:index")
    else:
        form = WorkerUpdateForm(instance=worker)
    return render(request, "pages/worker_update.html", {"form": form})
