#  --------View-------------------------------------------------

# @csrf_exempt
# def mob_verify_view(request):
#     try:
#         if not request.session['username']:
#             if request.method == 'POST':
#                 mob_no_v = JSONParser().parse(request)
#                 mob_exist = user_phone_detail.objects.filter(mob_no = mob_no_v['mob_no'])
#                 email_exist = user_basic_info.objects.filter(email = mob_no_v['email'])
                
#                 if mob_exist.exists():
#                     return JsonResponse({"exist":"Mobile no. already exist."},status = 406)
#                 elif email_exist.exists():
#                     return JsonResponse({"exist":"Email  already exist."},status = 406)
#                 else:
#                     mob_otp = generateOTP()
#                     email_otp = generateOTP()
#                     cache.set(mob_no_v['mob_no'],f"{mob_otp}-{email_otp}",60*3)
#                     send_mail('OTP',f'OTP is{email_otp,mob_otp}',settings.EMAIL_HOST_USER, 
#                         (mob_no_v['email'],),  fail_silently=False)
#                     return JsonResponse({'sent':f"OTP sent to mob_no {mob_no_v.validated_data['mob_no']}"},status = 201)
#                 return JsonResponse({'error':mob_no_v.errors},status = 400)
#             return JsonResponse({"method":f"invalid Method {request.method}"})   
#         return JsonResponse({"exist":f"The session is running for user {request.session['username']}"})
#     except Exception as e :
#             logging.warning(json.dumps({"Exception":e}))
           



# @csrf_exempt
# def otp_valid(request):
#     if request.method == "POST":
#         data = JSONParser().parse(request)
#         mob_no = data['mob_no']
#         mob_otp = int(data['mob_otp'])
#         email_otp = int(data['email_otp'])
#         # mob_data = verification.objects.filter(mob_no = mob_no)
#         # mob_data = mob_data[0]
#         mob_cache = cache.get(mob_no)
#         if mob_cache is not None:
#             mob_cache = mob_cache.split("-")
#             if int(mob_cache[0]) == int(mob_otp)  and  int(mob_cache[1]) ==int(email_otp) :
#                 cache.set(mob_no,"Is valid",)
#                 return JsonResponse({"verified":"User verified successfully"},safe = False,status = 201)
#             return JsonResponse({"error":f"Entered OTP{mob_otp ,email_otp} is not valid"},status = 400)
#         return JsonResponse({"timeout":"Time out"},status = 408)
#     return JsonResponse({"invalid":f"Requested method {request.method} is invalid"},status = 400)

# @csrf_exempt
# def validate_otp_password(request):
#     if request.method == "POST":
#         data = JSONParser().parse(request)
#         user = data['user']
#         otp_received = data['otp']
#         otp_get = cache.get(user)
#         if otp_get is not None:
#             if otp_received == otp_get:
#                 return JsonResponse({'matched':"OTP matched for {user}"},status = 200)
#             return JsonResponse ({"Invalid":"Sent OTP is not valid"},status = 403)
#         return JsonResponse({"timeout":"timeout error"},status = 408)
#     return JsonResponse({"invalid":f"The requested method {request.method} is not valid"})

# Model-----------------------------------------------------------------
# class verification(models.Model):

#     objects = None
#     id = models.AutoField(primary_key = True)
#     mob_no = models.BigIntegerField()
#     mob_otp = models.PositiveBigIntegerField()
#     email = models.EmailField( max_length=254,null = True,blank = True)
#     email_otp = models.PositiveBigIntegerField()
#     mob_verified = models.BooleanField(default=False)
#     email_verified = models.BooleanField(default = False)
#     device_token = models.TextField()

#     def __int__(self):
#         return self.mob_no

#     class Meta:
#         db_table = 'Verification'


# asd = ['usd', 'aed', 'afn', 'amd', 'ang', 'aoa', 'ars', 'aud', 'awg', 'azn', 'bam', 'bbd', 'bdt', 'bgn', 'bhd', 'bif',
#  'bmd', 'bnd', 'bob', 'brl', 'bsd', 'bwp', 'bzd', 'cad', 'cdf', 'chf', 'clp', 'cny', 'cop', 'crc', 'cve', 'czk', 'djf',
#  'dkk', 'dop', 'dzd', 'egp', 'etb', 'eur', 'fjd', 'fkp', 'gbp', 'gel', 'gip', 'gmd', 'gnf', 'gtq', 'gyd', 'hkd', 'hnl',
#  'hrk', 'htg', 'huf', 'idr', 'ils', 'inr', 'isk', 'jmd', 'jod', 'jpy', 'kes', 'kgs', 'khr', 'kmf', 'krw', 'kwd', 'kyd',
#  'kzt', 'lak', 'lbp', 'lkr', 'lrd', 'lsl', 'mad', 'mdl', 'mga', 'mkd', 'mmk', 'mnt', 'mop', 'mro', 'mur', 'mvr', 'mwk',
#  'mxn', 'myr', 'mzn', 'nad', 'ngn', 'nio', 'nok', 'npr', 'nzd', 'omr', 'pab', 'pen', 'pgk', 'php', 'pkr', 'pln', 'pyg',
#  'qar', 'ron', 'rsd', 'rub', 'rwf', 'sar', 'sbd', 'scr', 'sek', 'sgd', 'shp', 'sll', 'sos', 'srd', 'std', 'szl', 'thb',
#  'tjs', 'tnd', 'try','top', 'ttd', 'twd', 'tzs', 'uah', 'ugx', 'uyu', 'uzs', 'vnd', 'vuv', 'wst', 'xaf', 'xcd', 'xof',
#  'xpf', 'yer', 'zar', 'zmw', 'eek', 'lvl', 'svc', 'vef', 'ltl']
# df = []
# for asd in asd :
#     df.append((asd,asd))
#
# print(df)
#
#
# def home(request):
#     print('at_home')
#     timeout = 0.9
#     url = "http://www.youtube.com"
#     response = requests.get(url, timeout=timeout)
#     print(response,'home')
#     return JsonResponse("check_connection",safe = False)
#
#
# def check_connection(request):
#     url = "http://192.168.0.13:3000/user/"
#     timeout = .9
#     try:
#         response = requests.get(url, timeout=timeout)
#         print(response,'response')
#         print('ok')
#         return ("Ok")
#     except (requests.ConnectionError, requests.Timeout) as exception:
#         print('Dull')
#         return ("Dull")
#
#
# path("check_connection", check_connection),
# path("", home),
#
# net_speed = check_connection(request)
# print(net_speed, 'net_speed')