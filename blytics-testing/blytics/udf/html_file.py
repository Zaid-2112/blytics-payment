def transaction_html(data):
    html = ""
    for data_ in data:
        html += f"""
                    <tr>
                    <td width="40%";style="word-wrap:break-word;display:inline-block"><span>{data_[0]} </span></td>
                    <td width="20%";style="word-wrap:break-word;display:inline-block"><span>{data_[1]}</span></td>
                    <td width="20%";style="word-wrap:break-word;display:inline-block"><span>{data_[2]}</span></td>
                    <td width="9%";style="word-wrap:break-word;display:inline-block"><span>{data_[3]}</span></td>
                    <td width="10%";style="word-wrap:break-word;display:inline-block"><span>{data_[4]}</span></td>
                    </tr>
                """
    return html


