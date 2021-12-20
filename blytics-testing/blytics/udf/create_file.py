import csv
import pandas as pd
import datetime
import os
from blytics.settings import BASE_DIR
from udf.html_file import *
from fpdf import FPDF, HTMLMixin


class PDF(FPDF, HTMLMixin):
    pass


# data = (
#     ("First name", "Last name", "Age", "City"),
#     ("Jules", "Smith", "34", "San Juan"),
#     ("Mary", "Ramos", "45", "Orlando"),
#     ("Carlson", "Banks", "19", "Los Angeles"),
#     ("Lucas", "Cimon", "31", "Saint-Mahturin-sur-Loire"),
# )
#
# pdf = PDF()
# pdf.set_font_size(16)
# pdf.add_page()
# pdf.write_html(
#     f"""<table border="1"><thead><tr>
#     <th width="25%">{data[0][0]}</th>
#     <th width="25%">{data[0][1]}</th>
#     <th width="15%">{data[0][2]}</th>
#     <th width="35%">{data[0][3]}</th>
# </tr></thead><tbody><tr>
#     <td>{'</td><td>'.join(data[1])}</td>
# </tr><tr>
#     <td>{'</td><td>'.join(data[2])}</td>
# </tr><tr>
#     <td>{'</td><td>'.join(data[3])}</td>
# </tr><tr>
#     <td>{'</td><td>'.join(data[4])}</td>
# </tr></tbody></table>""",
# )
# pdf.output('media/log_files/table_html.pdf')


def populate_user_file(file_data: dict):
    try:
        with open("media/log_files/user.jay", 'r', encoding='UTF-8') as f:
            with open("media/log_files/user.jay", 'a', encoding='UTF-8') as f:
                f.write(
                    f"{file_data['id']} ,{file_data['first_name']} ,{file_data['last_name']} ,{file_data['dob']} ,{file_data['gender']} ,{file_data['mob_no']} ,{file_data['email']} ,{file_data['address']} ,{file_data['state']} ,{file_data['country']} ,{file_data['pin_code']} ,{file_data['local']} ,{file_data['primary']} ,{file_data['activity']} ,{datetime.datetime.now().date()} ")
                f.close()
        # convert_file('media/log_files/user.jay', 'media/log_files/user.csv')
    except Exception as e:
        with open("media/log_files/user.jay", 'w', encoding='UTF-8') as f:
            f.write(f'id ,first_name ,last_name ,dob ,gender ,mobile_no ,email ,address ,state ,country ,pin_code ,local ,primary ,activity ,date \n')
            f.writelines(
                f"{file_data['id']} ,{file_data['first_name']} ,{file_data['last_name']} ,{file_data['dob']} ,{file_data['gender']} ,{file_data['mob_no']} ,{file_data['email']} ,{file_data['address']} ,{file_data['state']} ,{file_data['country']} ,{file_data['pin_code']} ,{file_data['local']} ,{file_data['primary']} ,{file_data['activity']} ,{datetime.datetime.now().date()}")
            f.close()
    # convert_file('media/log_files/user.jay', 'media/log_files/user.csv')


def populate_mobile_file(device_data: dict):
    try:
        with open('media/log_files/device.jay', 'r', encoding='UTF-8') as f:
            with open('media/log_files/device.jay', 'a', encoding='UTF-8') as f:
                f.write(f"{device_data['id']}, {device_data['mob_no']}, {device_data['country_code']}, {device_data['version']},{device_data['device_id']}, {device_data['device_model']}, {device_data['activity']},{device_data['date']}, {device_data['user_id']}")
                f.close()
    except Exception as e:
        with open("media/log_files/device.jay", 'w', encoding='UTF-8') as f:
            f.write('id, mob. no., country code, version, device id, device model, activity, date, user_id \n')
            f.write(f"""{device_data['id']}, {device_data['mob_no']}, {device_data['country_code']}, {device_data['version']},{device_data['device_id']}, {device_data['device_model']}, {device_data['activity']},{device_data['date']}, {device_data['user_id']}""")
            f.close()


def populate_bvn_file(data: dict):
    try:
        with open('media/log_files/bvn_data.jay', 'r', encoding='UTF-8') as f:
            with open('media/log_files/bvn_data.jay', 'a', encoding='UTF-8') as f:
                f.write(f"{data['id']}, {data['bvn']}, {data['identity_proof']}, {data['identity_path']},{data['address_proof']}, {data['address_path']}, {data['activity']}, {data['date']},{data['user_id']}")
                f.close()
    except:
        with open('media/log_files/bvn_data.jay', 'w', encoding='UTF-8') as f:
            f.write('id, bvn, identity_proof, identity_path, address_proof,address_path, activity, date, user_id \n')
            f.write(f"{data['id']}, {data['bvn']}, {data['identity_proof']}, {data['identity_path']},{data['address_proof']}, {data['address_path']}, {data['activity']}, {data['date']},{data['user_id']}")
            f.close()


def populate_saving_file(data: dict):
    try:
        with open('media/log_files/saving_data.jay', 'r', encoding='UTF-8') as f:
            with open('media/log_files/saving_data.jay', 'a', encoding='UTF-8') as f:
                f.write(f"{data['id']}, {data['acc_no']}, {data['uuid']}, {data['purpose']}, {data['activity']},{data['populate_on']}, {data['user_id']}")
                f.close()
    except:
        with open('media/log_files/saving_data.jay', 'w', encoding='UTF-8') as f:
            f.write('id, acc_no, uuid, purpose, default, activity, date, user_id \n')
            f.write(f"{data['id']}, {data['acc_no']}, {data['uuid']}, {data['purpose']}, {data['default']}, {data['activity']},{data['populate_on']}, {data['user_id']}")
            f.close()


def populate_current_file(data: dict):
    try:
        with open('media/log_files/current_data.jay', 'r', encoding='UTF-8') as f:
            with open('media/log_files/current_data.jay', 'a', encoding='UTF-8') as f:
                f.write(f"{data['id']}, {data['acc_no']}, {data['uuid']}, {data['default']}, {data['activity']},{data['populate_on']},{data['user_id']}")
                f.close()
    except:
        with open('media/log_files/current_data.jay', 'w', encoding='UTF-8') as f:
            f.write('id, acc_no, uuid, activity, date, user_id \n')
            f.write(f"{data['id']}, {data['acc_no']}, {data['uuid']}, {data['default']}, {data['activity']},{data['populate_on']}, {data['user_id']}")
            f.close()


def populate_user_log(data:dict):
    try:
        with open("media/log_files/user_log.jay", 'r', encoding='UTF-8') as f:
            with open("media/log_files/user_log.jay", 'a', encoding='UTF-8') as f:
                f.write(f'{data.get("user_id")}, {data.get("action")} , {datetime.datetime.now()}')
                f.close()
    except:
        with open("media/log_files/user_log.jay", 'w', encoding='UTF-8') as f:
            f.write("user_id, action, datetime \n")
            f.write(f'{data.get("user_id")}, {data.get("action")} , {datetime.datetime.now()}')
            f.close()


def populate_internal_txn_file(data):
    try:
        with open("media/log_files/internal_txn.jay", 'r', encoding='UTF-8') as f:
            with open("media/log_files/internal_txn.jay", 'a', encoding='UTF-8') as f:
                f.write(f'{data.id}, {data.txn_amount}, {data.txn_status}, {data.user_sent_id}, {data.uuid_sent},{data.user_received_id},{data.uuid_received}, {datetime.datetime.now()}')
                f.close()
    except:
        with open("media/log_files/internal_txn.jay", 'w', encoding='UTF-8') as f:
            f.write('id, amount, status, user_sent, user_sent-uuid, user_received, user_receive_uuid,date \n')
            f.write(f"{data.id}, {data.txn_amount}, {data.txn_status}, {data.user_sent_id}, {data.uuid_sent},{data.user_received_id}, {data.uuid_received}, {datetime.datetime.now()}")
            f.close()


def populate_external_txn_file(data):
    try:
        with open("media/log_files/external_txn.jay", 'r', encoding='UTF-8') as f:
            with open("media/log_files/external_txn.jay", 'a', encoding='UTF-8') as f:
                f.write(f'{data.id}, {data.txn_amount}, {data.txn_status}, {data.txn_id}, {data.Euser}, {data.txn_via},{data.Buser_id}, {data.Buuid}, {datetime.datetime.now()}')
                f.close()
    except:
        with open("media/log_files/external_txn.jay", 'w', encoding='UTF-8') as f:
            f.write('id, amount, status, txn_id, EUser, txn_via, Buser, Buuid, date \n')
            f.write(f'{data.id}, {data.txn_amount}, {data.txn_status}, {data.txn_id}, {data.Euser}, {data.txn_via},{data.Buser_id}, {data.Buuid}, {datetime.datetime.now()}')
            f.close()


def convert_file(file_path, new_file):
    file_path = os.path.join(BASE_DIR, file_path)
    read_file = pd.read_csv(r'{}'.format(file_path))
    read_file.to_csv(r'{}'.format(new_file), index=None)



