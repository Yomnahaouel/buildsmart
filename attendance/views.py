from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseBadRequest
from django.utils import timezone
from .models import Attendance
from workers.models import Worker
from users.decorators import only_constructeur


@login_required
@only_constructeur
def today_attendance(request):
	"""Daily Attendance Board for the constructor.

	GET: render the board showing all workers and their status for today.
	POST: accept AJAX or form submissions to set/update a worker status for today.
	"""
	constructor = request.user
	today = timezone.localdate()

	# Get workers belonging to this constructor
	workers = Worker.objects.filter(constructeur=constructor).order_by('nom')

	if request.method == 'POST':
		# Expecting AJAX POST with 'worker_id' and 'status'
		worker_id = request.POST.get('worker_id') or request.POST.get('id')
		status = request.POST.get('status')
		if not worker_id or status not in [Attendance.STATUS_PRESENT, Attendance.STATUS_ABSENT]:
			return HttpResponseBadRequest('Invalid parameters')

		# Prevent marking for future days by forcing today's date
		date = today

		# Ensure worker belongs to constructor
		worker = get_object_or_404(Worker, pk=worker_id, constructeur=constructor)

		attendance, created = Attendance.objects.update_or_create(
			worker=worker,
			date=date,
			defaults={'status': status}
		)

		# Response for AJAX: current status and a flag whether created
		return JsonResponse({'worker_id': worker.pk, 'status': attendance.status, 'created': created})

	# Build a dict of today's attendance keyed by worker id
	todays = {a.worker_id: a for a in Attendance.objects.filter(worker__constructeur=constructor, date=today)}

	rows = []
	for w in workers:
		att = todays.get(w.pk)
		status = att.status if att else 'not_marked'
		rows.append({'worker': w, 'status': status, 'attendance': att})

	return render(request, 'attendance/daily_board.html', {'rows': rows, 'today': today})

# Create your views here.
