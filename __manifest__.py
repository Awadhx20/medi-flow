{
    "name": "MediFlow ERP",
    "version": "20.0.1.0",
    "summary": "Medical Clinic Management System",
    "author": "Awadh Balhool",
    "license": "LGPL-3",
    "depends": [
        'base',
        'web',
    ],
    "data": [
        'data/sequence.xml',
        "security/clinic_security.xml" ,
        "security/ir.access.csv", 
        "views/clinic_specialty_views.xml",
        'views/clinic_doctor_schedule_view.xml',
        "views/clinic_doctor_views.xml",    
        "views/clinic_patient_views.xml",    
        "views/clinic_appointment_view.xml", 
        "reports/clinic_prescription_report.xml",
        "views/clinic_visit_views.xml",    
   
        'views/appointment_booking_wizard_views.xml',
        "views/menu_view.xml",

    ],
    "application": True,
    "installable": True,
}
