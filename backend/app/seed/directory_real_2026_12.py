"""
Real directory content for Karachi (loaded by migration 0025).

Source: docs/reference/Humsafar_Directory_2026-12-08_v1.1.xlsx (Sarim; every number was checked by calling it).
One phone number per place (the first one); emails are not loaded. Home-care prices are left empty on purpose:
the fees depend on the service and are not one number in PKR. These rows are the data as of 9 Dec 2026, frozen:
change the content with a new migration, never by editing this file after it has been deployed.
"""

# (name, type, phone, lat, lng, address, city, services, open_24h, is_sample)
REAL_ORGANIZATIONS = [('The Aga Khan University Hospital (AKUH)',
  'hospital',
  '+92 21 111-911-911',
  24.8916400373629,
  67.0726259763269,
  'Stadium Road',
  'Karachi',
  None,
  True,
  False),
 ('Liaquat National Hospital', 'hospital', '(021) 111-456-456', 24.8910321042196, 67.0682733094662, 'Stadium Road', 'Karachi', None, True, False),
 ('LNH Pharmacy', 'pharmacy', '(021) 111-456-456', 24.8901302410656, 67.0677922208639, 'Stadium Road', 'Karachi', None, True, False),
 ('Indus Hospital & Health Network', 'hospital', '(021) 111 111 880', 24.8174639489002, 67.1114178908471, 'Korangi', 'Karachi', None, True, False),
 ('Dow Hospital Ojha Campus', 'hospital', '+92 21 111 362 273', 24.9437403403473, 67.1394942348934, 'Scheme 33', 'Karachi', None, True, False),
 ('Dr. Ziauddin Hospital Clifton Campus', 'hospital', '021-111-942-942', 24.8174088864994, 67.0079520960991, 'Clifton', 'Karachi', None, True, False),
 ('Dr. Ziauddin Hospital, North Nazimabad',
  'hospital',
  '021-36680805',
  24.9242740295305,
  67.045275354329,
  'North Nazimabad',
  'Karachi',
  None,
  True,
  False),
 ('Dr. Ziauddin Hospital, Keamari', 'hospital', '021-32851881', 24.8260366745609, 66.9826375831618, 'Keamari', 'Karachi', None, True, False),
 ('Saifee Hospital', 'hospital', '021-36789400', 24.9315701496739, 67.0392664597103, 'North Nazimabad', 'Karachi', None, True, False),
 ('National Institute of Cardiovascular Diseases (NICVD)',
  'hospital',
  '021-99201271',
  24.8536129991299,
  67.0397044529834,
  'Saddar / Cantt',
  'Karachi',
  None,
  True,
  False),
 ('Tabba Heart Institute', 'hospital', '021-111-844-844', 24.9189914592446, 67.0634764224182, 'F.B. Area', 'Karachi', None, True, False),
 ('Memon Medical Institute Hospital (24-hr pharmacy)',
  'hospital',
  '021 111 664 664',
  24.9455632303944,
  67.1464222199272,
  'Safoora Chowrangi',
  'Karachi',
  'Hospital, 24-hour pharmacy',
  True,
  False),
 ('Dr. Ruth K. M. Pfau Civil Hospital Karachi',
  'hospital',
  '(021) 99215740',
  24.8587898238563,
  67.0095122846579,
  'Saddar',
  'Karachi',
  None,
  True,
  False),
 ('Jinnah Postgraduate Medical Centre (JPMC)',
  'hospital',
  '(021) 99201300',
  24.8523589981099,
  67.0433910318956,
  'Saddar',
  'Karachi',
  None,
  True,
  False),
 ('Chughtai Lab, Karachi, Safoora', 'laboratory', '03-111-456-789', 24.9372952, 67.147255, 'Safoora', 'Karachi', None, False, False),
 ('Excel Labs', 'laboratory', '0300-0800327', 24.8742598921658, 67.0739001825419, 'Shaheed e Millat', 'Karachi', None, False, False),
 ('Edhi Foundation', 'ambulance', '+92 21 32413232', None, None, 'Karachi', 'Karachi', None, True, False),
 ('Chhipa Welfare Association', 'ambulance', '+92-21-111-92-1020', None, None, 'Karachi', 'Karachi', None, True, False),
 ('Sindh Integrated Emergency & Health Services', 'ambulance', '(021) 111 111 823', None, None, 'Karachi', 'Karachi', None, True, False)]

# (name, specialization, service_charge, charge_unit, contact, bio, city, experience_years, is_sample)
REAL_PROVIDERS = [('Aga Khan University Hospital - Home Health Services',
  'home_care',
  None,
  'per_visit',
  '+92 21 111-911-911',
  'Long-Stay Home Care\n'
  'Home Nursing - Short Procedures\n'
  'Home Physician Consultation\n'
  'Home Physiotherapy\n'
  'CarePartner - Home Health Packages\n'
  'Home Medical Equipment',
  'Karachi',
  None,
  False),
 ('Liaquat National Hospital - Home Health Care',
  'home_care',
  None,
  'per_visit',
  '0300-0659908',
  'Doctor’s visit: Call us at 0300-0659908 & 021-34413116\n'
  'Monday to Saturday: 9:00 am to 5:00 pm. Nurse visit:Call us at 0300-0659908 & 021-34413116\n'
  'Monday to Saturday: 9:00 am to 5:00 pm. Physiotherapist visit: Call us at 0326-8336165 & 021-34412216\n'
  'Monday to Friday, 9:00 am to 5:00 pm.\n'
  'Saturday, 9:00 am to 1:00 pm. Home Laboratory Sample Collection: Call us at 0346-8242081 & 021-34413193\n'
  'Monday to Saturday, 9:00 am to 7:00 pm.\n'
  'Sunday, 9:00 am to 5:00 pm. Medicine Delivery at your Home from our Pharmacy: Call us at 0300-0458646 & 021-34412658\n'
  'Monday to Saturday, 9:00 am to 5:00 pm. X-Ray at Home: Call us at 0334-3528254\n'
  'Monday to Saturday, 9:00 am to 7:00 pm. Ultrasound Service at Your Doorstep: Call us at 0334-3528254\n'
  'Monday to Saturday, 9:00 am to 7:00 pm.',
  'Karachi',
  None,
  False)]
