import requests
from bs4 import BeautifulSoup
from lxml import html
import json
import re


url = 'https://ufahimchistka.ru/reception/'
# Получение HTML
response = requests.get(url)
if response.status_code == 200:
    print(response.status_code)
    soup = BeautifulSoup(response.text, 'html.parser')
else: print(response.status_code)


tree = html.fromstring(response.content)


def coordinates (rout_xp):
    """
    Собирает список словарей {адрес: координаты}.

    Из полученного списка с информацией (преобразуя его в строку)
    срезами собираем словарь формата {адрес: координаты} (адрес - строка, координаты - список).
    Словарь исключает ошибочное присвоение координат при дальнейшем группировке необходимой информации по каждой химчистке.
    :param rout_xp: путь xpath с адресами и координатами
    :return: список словарей, {адрес: координаты}
    """
    info = tree.xpath(rout_xp)

    # a — это список, полученный из xpath
    script_text = info[0] if info else ''

    # Регулярное выражение для поиска всех вхождений между "new ymaps.Placemark(" и "balloonContent:"
    pattern = r'new ymaps\.Placemark\((.*?)\s*balloonContent:'
    matches = re.findall(pattern, script_text, re.DOTALL)
    cleaned_matches = [re.sub(r'{\n\s*hintContent:\s*|"\n\s*| |\n|', '', match) for match in matches]


    coord_slovar = {}
    for i in cleaned_matches:
        coord_add = i.split(",'")
        coord_vse = coord_add[0].split(',')

        #срез конретного адреса и координат
        add = coord_add[1][:-2]
        coord1 = coord_vse[0][1:]
        coord2 = coord_vse[1][:-1]

        latlon = []
        latlon.append(coord1)
        latlon.append(coord2)

        coord_slovar[add]=latlon

    return coord_slovar

# словарь адресов и их координат
lat = coordinates('/html/body/script[2]/text()')

#название
name = tree.xpath('/html/head/title/text()')
name_str = ''.join(name)[18:]

#город
city_list = tree.xpath('/html/body/aside/div/div[2]/address[5]/text()')
city = ','.join(city_list)[0:3]

#общий номер телефона
contact = soup.find_all('address', class_='address')
at_all_phone_numder = []
for elem in contact:
    nomder = elem.text
    if '+' in nomder:
        at_all_phone_numder.append(nomder.replace(' ',''))

at_all_phone_numder_str = ', '.join(at_all_phone_numder)

#все блоки с информацией по каждой химчитске
unification_all_cleaning = soup.find_all('div', class_='col mb-4')

#группирование необходимой информации для каждой химчистки
all_cleaning = []
for i in unification_all_cleaning:
    one_cleaning = {'name': '',
                    'address': '',
                    'latlon': None,
                    'phones': [],
                    'working_house': []}
    address = i.find('div', class_='card-header').text
    one_cleaning['address'] = city + '-' + address

    # проверка по адресу и присвоение координат
    for key in lat:
        if key == address.replace(' ',''):
            one_cleaning['latlon'] = lat[key]

    # сбор телефона, времени работы и вида работ по каждой химчистке
    tel_workHouse_name = i.find('p', class_='card-text').get_text(separator='\n')
    w_t_n = tel_workHouse_name.split('\n')

    #добавление в карточку отдельного номера телефона
    one_cleaning.setdefault('phones', []).extend([at_all_phone_numder_str, w_t_n[1]])
    #добавление в карточку времени работы
    one_cleaning['working_house'] = w_t_n[2:5]

    #проверка и добавление вида работ пункта химчистки
    if '-' not in w_t_n[-1]:
        one_cleaning['name'] = name_str + ';' + w_t_n[0] + ';' + w_t_n[-1]
    else:
        one_cleaning['name'] = name_str + ';' + w_t_n[0]


    # сбор списка с информацией по каждой химчистке
    all_cleaning.append(one_cleaning)


with open('all_cleaning.json', 'w', encoding='utf-8') as file:
    json.dump(all_cleaning, file, ensure_ascii=False, indent=4)
