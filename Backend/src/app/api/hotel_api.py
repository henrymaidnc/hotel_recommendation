from flask import Blueprint, request, jsonify
from flask_bcrypt import Bcrypt
from app import db,bcrypt,app
from app.models.user_model import User
from app.models.hotel_model import Hotel
import jwt
from functools import wraps
import os
import pickle
import numpy as np
from sqlalchemy import desc
import datetime
import config
import re
import json
import glob
import pandas as pd 

hotel_api = Blueprint('hotels', __name__, url_prefix='/hotels')


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        if 'user-access-token' in request.headers:
            token = request.headers['user-access-token']

        if not token:
            return jsonify({'message' : 'Token is missing!'}), 401

        try:
            data = jwt.decode(token, config.SECRET_KEY)
            current_user = User.query.filter_by(username=data['username']).first()
        except jwt.ExpiredSignatureError as e1:
            return jsonify({'message': 'token expired, please login again'}),401
        except:
            return jsonify({'message' : 'Token is invalid!'}), 401

        return f(current_user, *args, **kwargs)

    return decorated


def token_required_role_hotel_owner(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        if 'user-access-token' in request.headers:
            token = request.headers['user-access-token']

        if not token:
            return jsonify({'message' : 'Token is missing!'}), 401

        try:
            data = jwt.decode(token, config.SECRET_KEY)
            if data['role'] != "HOTEL_OWNER":
                return jsonify({'message' : 'Permission denied '}), 401
            current_user = User.query.filter_by(username=data['username']).first()
        except jwt.ExpiredSignatureError as e1:
            return jsonify({'message': 'token expired, please login again'}),401
        except:
            return jsonify({'message' : 'Token is invalid!'}), 401

        return f(current_user, *args, **kwargs)

    return decorated


def token_required_role_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        if 'user-access-token' in request.headers:
            token = request.headers['user-access-token']

        if not token:
            return jsonify({'message' : 'Token is missing!'}), 401

        try:
            data = jwt.decode(token, config.SECRET_KEY)
            if data['role'] != "ADMIN":
                return jsonify({'message' : 'Permission denied '}), 401
            current_user = User.query.filter_by(username=data['username']).first()
        except jwt.ExpiredSignatureError as e1:
            return jsonify({'message': 'token expired, please login again'}),401
        except:
            return jsonify({'message' : 'Token is invalid!'}), 401

        return f(current_user, *args, **kwargs)

    return decorated

@hotel_api.route('/get_list_city',methods=['GET'])
def get_list_city():
    try:
        list_city = []
        files = os.listdir(config.PATH_MODEL_ML)
        for f in files:
            list_city.append(f.split(".")[0])
        return custom_response(list_city,200)
    except Exception as e:
        return custom_response(str(e),500)


def load_pickle(filename):
    with open(filename, 'rb') as handle:
        data = pickle.load(handle)
    return data

@hotel_api.route('/get_features',methods=['POST'])
def get_features():
    try:
        city = request.get_json()['city']
        filename = config.PATH_DATA + 'list_of_pro_hotel_'+ city +'.pickle'
        list_feature = load_pickle(filename)
        return custom_response(list_feature,200)
    except Exception as e:
        return custom_response(str(e),500)


def predict(city,rating,price,pro_predict,k = 20):
    with open('models/'+city+'.pickle', 'rb') as handle:
        clf = pickle.load(handle)
    with open('data/list_of_pro_hotel_'+city+'.pickle', 'rb') as handle:
        list_of_pro = pickle.load(handle)
    
    X = [rating,int(price/config.UNIT_PRICE)]
    
    for i in range (5):
        X.append(X[1])

    for pro in list_of_pro:
        if pro in pro_predict:
            X.append(1)
        else:
            X.append(0)

    p = np.array(clf.decision_function([X]))

    ind = np.argpartition(p[0], -k)[-k:]

    y = []
    for i in ind:
        y.append((city+str(i)).replace(" ",""))
    return y

@hotel_api.route('/get_predicted_hotels',methods=['POST'])
def get_predicted_hotels():
    data = request.get_json()
    city = data['city']
    rating = data['rating']
    price = data['price']
    list_feature = data['list_feature']
    ids = predict(city,rating,price,list_feature)
    list_hotels = []
    try:
        for id in ids:
            hotel = Hotel.query.filter_by(id=id).first()
            list_hotels.append({
            "id" : hotel.id,
            "hotel_owner_id" : hotel.users.username,
            "status" : hotel.status,
            "city" : hotel.city,
            "name" : hotel.name,
            "link" : hotel.link,
            "img" : hotel.img,
            "address" : hotel.address,
            "rating" : hotel.rating,
            "price" : hotel.price
            })  
        return custom_response(list_hotels,200)
    except Exception as e:
        return custom_response({ 'error': str(e)},400)

@hotel_api.route('/get_top_hotels',methods=['POST'])
def get_top_hotels():
    data = request.get_json()
    city = data['city']
    hotels = Hotel.query.filter_by(city = city).order_by(desc(Hotel.rating))
    list_hotels = []
    count = 0
    try:
        for hotel in hotels:
            count +=1
            list_hotels.append({
                "id" : hotel.id,
                "hotel_owner_id" : hotel.users.username,
                "status" : hotel.status,
                "city" : hotel.city,
                "name" : hotel.name,
                "link" : hotel.link,
                "img" : hotel.img,
                "address" : hotel.address,
                "rating" : hotel.rating,
                "price" : hotel.price
            })
            if count == 10:
                break
        return custom_response(list_hotels,200)
    except Exception as e:
        return custom_response({ 'error': str(e)},400)

@hotel_api.route('/get_all_hotels_active', methods=['GET'])
@token_required_role_admin
def get_all_hotels_active(current_user):
    hotels = Hotel.query.filter_by(status='ACTIVE').all()
    listHotels = []
    for hotel in hotels:
        listHotels.append({
            "id" : hotel.id,
            "hotel_owner" : hotel.users.username,
            "status" : hotel.status,
            "city" : hotel.city,
            "name" : hotel.name,
            "link" : hotel.link,
            "img" : hotel.img,
            "address" : hotel.address,
            "rating" : hotel.rating,
            "price" : hotel.price
        })
    return custom_response(listHotels,200)


@hotel_api.route('/get_all_hotels', methods=['GET'])
@token_required_role_admin
def get_all_hotels(current_user):
    hotels = Hotel.query.all()
    listHotels = []
    for hotel in hotels:
        listHotels.append({
            "id" : hotel.id,
            "hotel_owner" : hotel.users.username,
            "status" : hotel.status,
            "city" : hotel.city,
            "name" : hotel.name,
            "link" : hotel.link,
            "img" : hotel.img,
            "address" : hotel.address,
            "rating" : hotel.rating,
            "price" : hotel.price
        })
    return custom_response(listHotels,200)

@hotel_api.route('/get_one_hotel/<string:hotel_id>',methods=['GET'])
def get_one_hotel(hotel_id):
    res = [re.findall(r'(\w+?)(\d+)', hotel_id)[0]] 
    files = [f for f in glob.glob(config.PATH_DATA + "train/*.csv", recursive=True)]
    for f in files:
        if len(f.split("/")[-1].split(".")[0].split(" ")) > 2:
            city = f.split("/")[-1].split(".")[0].split(" ")[0] + f.split("/")[-1].split(".")[0].split(" ")[1] + f.split("/")[-1].split(".")[0].split(" ")[2]
        else:
            city = f.split("/")[-1].split(".")[0].split(" ")[0] + f.split("/")[-1].split(".")[0].split(" ")[1] 
        if res[0][0] == city:
            data = pd.read_csv(config.PATH_DATA + "train/" + str(f.split("/")[-1]))
            break
    
    hotel = Hotel.query.filter_by(id=hotel_id).first()
    if not hotel:
        return custom_response({'error' : 'No hotel found!'},404)
    dict_utilities = dict()
    for i , val in enumerate(data[data["id"] == hotel_id].columns):
        if i < 8:
            continue
        dict_utilities[str(data[data["id"] == hotel_id].columns[i])] = data[data["id"] == hotel_id].values[0][i]
    result = {
        "id" : hotel.id,
        "hotel_owner" : hotel.users.username,
        "status" : hotel.status,
        "city" : hotel.city,
        "name" : hotel.name,
        "link" : hotel.link,
        "img" : hotel.img,
        "address" : hotel.address,
        "rating" : hotel.rating,
        "price" : hotel.price
    }
    return custom_response({"detail_hotels" : result , "utilities" : dict_utilities},200)

@hotel_api.route('/add_hotel', methods=['POST'])
@token_required_role_hotel_owner
def add_hotel(current_user):
    data = request.get_json()
    hotel_id = data['city'].replace(" ","") + str(current_user.id) + str(int(datetime.datetime.now().timestamp()))  
    hotel_owner_id = current_user.id
    status = "INACTIVE"
    city = data['city']
    name = data['name']
    link = data['link']
    img = data['img']
    address = data['address']
    rating = data['rating']
    price = data['price']
    new_hotel = Hotel(hotel_id,hotel_owner_id,status,city,name,link,img,address,rating,price)
    db.session.add(new_hotel)
    db.session.commit()
    return custom_response({"success" : "Add hotel has been completed!"},200)

@hotel_api.route('/delete_hotel/<string:hotel_id>' , methods=['DELETE'])
@token_required
def delete_hotel(current_user,hotel_id):
    try:
        hotel = Hotel.query.filter_by(id=hotel_id).first()
        if not hotel:
            return custom_response({'error' : 'No hotel found in cart!'},404)
        db.session.delete(hotel)
        db.session.commit()
        return custom_response({'success' : 'Delete hotel has been completed!'},200)
    except Exception as e:
        return custom_response({"error" : str(e) } ,400)

# @hotel_api.route('/get_information_of_cart',methods=['GET'])
# @token_required
# def get_information_of_cart(current_user):
#     cart = Cart.query.filter_by(uid=current_user.id).all()
#     listProduct = []
#     total_price = 0
#     for idx,product in enumerate(cart):
#         listProduct.append({
#             "id" : int(str(cart[idx])),
#             "pid" : product.products.id,
#             "product_name" : product.products.product_name,
#             "price" : product.products.price,
#             "description" : product.products.description,
#             "available" : product.products.available,
#             "category" : product.products.category,
#             "picture" : product.products.picture,
#             "created" : product.products.created,
#             "modified" : product.products.modified
#         })
#         total_price += product.products.price

#     return custom_response({"product_infomation" : listProduct,"total_product" : len(listProduct),"total_price" : total_price},200)

def custom_response(res, status_code):
  """
  Custom Response Function
  """
  return jsonify(
    mimetype="application/json",
    response=res,
    status=status_code
  )
