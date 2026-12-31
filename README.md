# MediFlow ERP

A learning project for Odoo 20 that connects clinic reception, appointment
scheduling, doctor consultations and prescription reporting.

## Workflow

1. Configure a doctor, specialty and weekly working hours.
2. Book a patient into an available 15-minute slot.
3. Confirm the appointment and check in on the appointment date.
4. Open Waiting Queue and start the consultation.
5. Record the assessment, diagnosis and treatment plan. Add a prescription if needed.
6. Complete the visit after entering a diagnosis. Print the prescription when it contains medicines.

The visit form includes **Previous Visits** for the same patient's completed
visits. Waiting Queue is refreshed manually in Odoo.

## Structure

- `models/` contains clinic records, appointment validation and visit workflows.
- `wizard/` generates available booking slots and supports rescheduling.
- `views/` defines forms, lists, searches and menus.
- `reports/` contains the QWeb prescription report.
- `tests/` contains workflow and report tests.


## Interface previews

The following interface illustrations use synthetic data and show the intended
doctor workflow. They are visual examples, not Odoo screenshots.

### Waiting Queue

![Waiting Queue interface illustration](docs/images/waiting-queue.png)

### Clinic Visit

![Clinic Visit interface illustration](docs/images/clinic-visit.png)

### Prescription PDF

Sample prescription report preview with fictional data.

![Prescription report preview](docs/images/prescription.png)
## Run locally

Install the module from the Odoo addons directory. Link each doctor to the
corresponding Odoo user and configure weekly working hours before booking.

To update an existing development database, stop the running Odoo process and
run from the Odoo project directory.

```powershell
.\venv\Scripts\python.exe .\odoo\odoo-bin -c odoo.conf -d odoo_dev -u medi_flow --stop-after-init
```

## Validation

On a disposable database, run the module tests with

```powershell
.\venv\Scripts\python.exe .\odoo\odoo-bin -c odoo.conf -d medi_flow_test -i medi_flow --test-enable --test-tags /medi_flow --stop-after-init --http-port=0
```

For a browser demonstration, use synthetic patient data and walk through
booking, check-in, consultation, completion and prescription printing. Check
the PDF layout with multiple medicines and long instructions.

## Scope

This is an educational project. Billing and a doctor dashboard are outside
the current scope.