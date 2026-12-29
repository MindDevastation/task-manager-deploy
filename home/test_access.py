"""Regression coverage for task ownership and role boundaries."""
from datetime import date
from django.test import TestCase, Client
from django.urls import reverse
from home.models import Task, TaskType, Worker


class TaskAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = Worker.objects.create_user(username='alice', email='alice@example.test')
        cls.bob = Worker.objects.create_user(username='bob', email='bob@example.test')
        cls.staff = Worker.objects.create_user(username='manager', is_staff=True)
        kind = TaskType.objects.create(name='Demo')
        cls.first = Task.objects.create(name='Assigned alpha', description='Alice only',
                                        deadline=date.today(), task_type=kind,
                                        priority=Task.Priority.HIGH)
        cls.first.assignees.add(cls.alice)
        cls.second = Task.objects.create(name='Assigned beta', description='Bob only',
                                         deadline=date.today(), task_type=kind,
                                         priority=Task.Priority.LOW)
        cls.second.assignees.add(cls.bob)

    def url(self, name, task=None):
        return reverse(f'home-app:{name}', args=[task.pk] if task else [])

    def test_anonymous_endpoints_redirect(self):
        for action in ('task-list', 'task-create', 'workers-list'):
            with self.subTest(action=action):
                self.assertEqual(self.client.get(self.url(action)).status_code, 302)
        for action in ('task-detail', 'task-update', 'task-delete'):
            with self.subTest(action=action):
                self.assertEqual(self.client.get(self.url(action, self.first)).status_code, 302)
        self.assertEqual(self.client.post(self.url('task-toggle-status', self.first)).status_code, 302)
        self.first.refresh_from_db()
        self.assertFalse(self.first.is_completed)

    def test_dashboard_default_and_repeated_priority(self):
        self.client.force_login(self.alice)
        for query in ({}, {'priority': 'High'}, {'priority': ['High', 'Low']}):
            response = self.client.get(self.url('index'), query)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, self.first.name)
            self.assertNotContains(response, self.second.name)

    def test_worker_cannot_read_or_toggle_unassigned(self):
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(self.url('task-detail', self.second)).status_code, 404)
        self.assertEqual(self.client.post(self.url('task-toggle-status', self.second)).status_code, 404)
        self.second.refresh_from_db()
        self.assertFalse(self.second.is_completed)

    def test_worker_cannot_manage_tasks(self):
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(self.url('task-create')).status_code, 403)
        for action in ('task-update', 'task-delete'):
            with self.subTest(action=action):
                self.assertEqual(self.client.post(self.url(action, self.first), {}).status_code, 403)
        self.assertTrue(Task.objects.filter(pk=self.first.pk).exists())

    def test_worker_can_toggle_own_task(self):
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(self.url('task-toggle-status', self.first)).status_code, 405)
        self.assertEqual(self.client.post(self.url('task-toggle-status', self.first)).status_code, 302)
        self.first.refresh_from_db()
        self.assertTrue(self.first.is_completed)

    def test_worker_detail_and_directory_private(self):
        self.client.force_login(self.alice)
        own = self.client.get(reverse('home-app:worker-detail', args=[self.alice.pk]))
        self.assertEqual(own.status_code, 200)
        self.assertContains(own, self.first.name)
        self.assertEqual(self.client.get(reverse('home-app:worker-detail', args=[self.bob.pk])).status_code, 404)
        listing = self.client.get(self.url('workers-list'))
        self.assertEqual(listing.status_code, 200)
        self.assertNotContains(listing, self.bob.email)

    def test_staff_sees_all_and_can_delete(self):
        self.client.force_login(self.staff)
        response = self.client.get(self.url('task-list'))
        self.assertContains(response, self.first.name)
        self.assertContains(response, self.second.name)
        self.assertRedirects(self.client.post(self.url('task-delete', self.second)), self.url('task-list'))
        self.assertFalse(Task.objects.filter(pk=self.second.pk).exists())

    def test_priority_filter_and_invalid_value(self):
        self.client.force_login(self.staff)
        response = self.client.get(self.url('task-list'), {'priority': 'high'})
        self.assertContains(response, self.first.name)
        self.assertNotContains(response, self.second.name)
        response = self.client.get(self.url('task-list'), {'priority': 'invalid'})
        self.assertContains(response, self.first.name)
        self.assertContains(response, self.second.name)

    def test_toggle_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.alice)
        self.assertEqual(client.post(self.url('task-toggle-status', self.first)).status_code, 403)
        self.first.refresh_from_db()
        self.assertFalse(self.first.is_completed)

    def test_staff_creates_and_updates_task(self):
        self.client.force_login(self.staff)
        data = {
            'name': 'New task', 'description': 'New description',
            'deadline': '2027-01-03', 'priority': Task.Priority.MEDIUM,
            'task_type': self.first.task_type_id, 'assignees': [self.bob.pk],
        }
        self.assertRedirects(self.client.post(self.url('task-create'), data), self.url('task-list'))
        new_task = Task.objects.get(name='New task')
        self.assertEqual(list(new_task.assignees.all()), [self.bob])
        data['name'] = 'Updated task'
        self.assertRedirects(self.client.post(self.url('task-update', new_task), data), self.url('task-list'))
        new_task.refresh_from_db()
        self.assertEqual(new_task.name, 'Updated task')

    def test_combined_filters_and_hidden_management_actions(self):
        self.client.force_login(self.alice)
        response = self.client.get(self.url('task-list'), {'priority': 'high', 'status': 'pending', 'search': 'alpha'})
        self.assertContains(response, self.first.name)
        self.assertNotContains(response, self.second.name)
        self.assertNotContains(response, self.url('task-create'))
        self.assertNotContains(response, self.url('task-update', self.first))
        self.assertNotContains(response, self.url('task-delete', self.first))
        self.assertNotContains(self.client.get(self.url('task-list'), {'status': 'completed'}), self.first.name)

    def test_login_redirect_targets_valid_route(self):
        url = self.url('task-list')
        self.assertRedirects(self.client.get(url), reverse('login') + '?next=' + url)
