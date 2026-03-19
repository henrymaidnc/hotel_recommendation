import pickle
import os 
import pandas as pd

citys = ['Ho Chi Minh',
        'Da Nang',
        'Ha Noi',
        'Nha Trang',
        'Da Lat',
        'Vung Tau',
        'Sa pa',
        'Hue']

# import sys
# city = sys.argv[1]
# print(city)
for city in citys:
    print(city)
    with open('data/raw_data_hotel_'+city+'.pickle', 'rb') as handle:
        data_hotel = pickle.load(handle)
    with open('data/list_of_pro_hotel_'+city+'.pickle', 'rb') as handle:
        list_of_pro = pickle.load(handle)

    print(len(data_hotel))

    data = []

    for hotel in data_hotel:
        tmp = [hotel,city,data_hotel[hotel]['name'],data_hotel[hotel]['link'],data_hotel[hotel]['img'],data_hotel[hotel]['address'],data_hotel[hotel]['rating'],data_hotel[hotel]['price']]
        for pro in list_of_pro:
            if pro in data_hotel[hotel]['properties']:
                tmp.append(1)
            else:
                tmp.append(0)
        data.append(tmp)

    properties = ['id','city','name','link','img','address','rating','price']
    for p in list_of_pro:
        properties.append(p)

    df = pd.DataFrame(data)
    df.to_csv('data/train/'+city+'.csv',encoding='utf-8-sig',index = False,header = properties)
