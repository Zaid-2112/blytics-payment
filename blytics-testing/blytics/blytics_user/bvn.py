import random
from django.http import JsonResponse
from rest_framework.parsers import JSONParser
from django.views.decorators.csrf import csrf_exempt

# bvn_list = []
# for _ in range(50):
#     bvn_list.append( ''.join(["{}".format(random.randint(0, 9)) for num in range(0, 10)]))

# print(bvn_list)

bvn_list = ['0351003275', '3560301507', '2469333089', '1358621002', '8786032495', '5842835608', '6291749128',
            '7724318058', '9011931847', '9278179017',
            '2641841391', '8145221949', '9913854533', '5558656229', '1432601667', '5021180731', '4796188011',
            '0265876707', '4736234337', '6223227601',
            '4468295555', '0423612109', '9298908390', '7741862640', '6325131591', '3561452363', '8674868946',
            '7364877939', '3751589595', '7027842200',
            '0577179790', '4943525463', '4474888756', '4904099440', '7046738550', '4680536404', '1718955499',
            '3416378124', '7313488829', '3972472636',
            '6800350014', '2085483153', '5438156798', '8712463878', '3743713394', '0179888413', '3969462307',
            '8766408259', '0066174245', '4867187284']


@csrf_exempt
def bvn_check(request):
    bvn = JSONParser().parse(request)

    if str(bvn['bvn_no']) in bvn_list:
        return JsonResponse({"is_verified": True})
    else:
        return JsonResponse({"is_verified": True})


@csrf_exempt
def check_doc_stub(request):
    document = JSONParser().parse(request)
    return JsonResponse({"is_verified":True})
