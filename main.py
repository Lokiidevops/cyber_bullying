# main.py
import os
import base64
import io
import math
import re  # ADDED - Missing import
from flask import Flask, flash, render_template, Response, redirect, request, session, abort, url_for
import mysql.connector
import hashlib
import datetime
from datetime import datetime
from datetime import date
import random
from urllib.request import urlopen
import webbrowser

# Fix for matplotlib in Flask
import matplotlib
matplotlib.use('Agg')  # Must be before importing pyplot
import matplotlib.pyplot as plt

import pandas as pd
import numpy as np
from werkzeug.utils import secure_filename
from PIL import Image
import urllib.request
import urllib.parse
import socket    
import csv
import xlrd 
import seaborn as sns
from collections import OrderedDict

# NLP and ML imports
from textblob import TextBlob
from collections import Counter
import plotly.express as px
import gensim
from gensim.parsing.preprocessing import remove_stopwords, STOPWORDS
from gensim.parsing.porter import PorterStemmer
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import GridSearchCV
from sklearn.svm import LinearSVC, SVC
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression, SGDClassifier

# ADDED - Missing imports
try:
    from wordcloud import WordCloud, STOPWORDS as WC_STOPWORDS
except ImportError:
    print("WordCloud not installed")

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'abcdef'

#######
UPLOAD_FOLDER = 'static'
ALLOWED_EXTENSIONS = {'csv'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Database connection
mydb = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    charset="utf8",
    database="cyber_bullying"
)

# FIXED REGEX FUNCTIONS - Using raw strings
def remove_twitter(text):
    return re.sub(r'@\S+|https?:\S+|http?:\S+|[^A-Za-z0-9]+', ' ', text)

def remove_hashtag(text):
    return re.sub(r"#[A-Za-z0-9_]+", ' ', text)

# ADDED - Placeholder for PyTorch functions to avoid errors
def train_data(train_loader):
    """Placeholder for training function"""
    print("Training function called - PyTorch not implemented")
    return None

def test_data():
    """Placeholder for testing function"""
    print("Testing function called - PyTorch not implemented")
    return None

# Define placeholder variables for PyTorch
DEVICE = None
EPOCHS = 10
model = None
criterion = None
optimizer = None
train_loader = None
valid_loader = None
test_loader = None

plt.style.use('fivethirtyeight')

@app.route('/', methods=['GET', 'POST'])
def index():
    msg = ""
    if request.method == 'POST':
        uname = request.form['uname']
        pwd = request.form['pass']
        cursor = mydb.cursor()
        cursor.execute('SELECT * FROM register WHERE uname = %s AND pass = %s AND dstatus=0', (uname, pwd))
        account = cursor.fetchone()
        if account:
            session['username'] = uname
            ff = open("user.txt", "w")
            ff.write(uname)
            ff.close()
            return redirect(url_for('userhome'))
        else:
            msg = 'Incorrect username/password!'

    return render_template('index.html', msg=msg)

@app.route('/login', methods=['GET', 'POST'])
def login():
    msg = ""
    
    if request.method == 'POST':
        uname = request.form['uname']
        pwd = request.form['pass']
        cursor = mydb.cursor()
        cursor.execute('SELECT * FROM admin WHERE username = %s AND password = %s', (uname, pwd))
        account = cursor.fetchone()
        if account:
            session['username'] = uname
            return redirect(url_for('admin'))
        else:
            msg = 'Incorrect username/password!'
    return render_template('login.html', msg=msg)

@app.route('/register', methods=['GET', 'POST'])
def register():
    msg = ""
    mycursor = mydb.cursor()
    mycursor.execute("SELECT max(id)+1 FROM register")
    maxid = mycursor.fetchone()[0]
    if maxid is None:
        maxid = 1
        
    if request.method == 'POST':
        name = request.form['name']
        gender = request.form['gender']
        dob = request.form['dob']
        mobile = request.form['mobile']
        email = request.form['email']
        city = request.form['city']
        profession = request.form['profession']
        aadhar = request.form['aadhar']
        uname = request.form['uname']
        pass1 = request.form['pass']
        
        cursor = mydb.cursor()
        now = datetime.now()
        rdate = now.strftime("%d-%m-%Y")
    
        sql = "INSERT INTO register(id,name,gender,dob,mobile,email,city,profession,aadhar,uname,pass,rdate) VALUES (%s,%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
        val = (maxid, name, gender, dob, mobile, email, city, profession, aadhar, uname, pass1, rdate)
        cursor.execute(sql, val)
        mydb.commit()            
        print(cursor.rowcount, "Registered Success")
        
        if cursor.rowcount == 1:
            return redirect(url_for('index'))
        else:
            msg = 'Already Exist'
    return render_template('/register.html', msg=msg)

@app.route('/userhome', methods=['GET', 'POST'])
def userhome():
    msg = ""
    uname = ""
    
    if 'username' in session:
        uname = session['username']
        
    mycursor = mydb.cursor()
    mycursor.execute("SELECT * FROM register where uname=%s", (uname,))
    data = mycursor.fetchone()

    return render_template('userhome.html', msg=msg, data=data)

@app.route('/user_post', methods=['GET', 'POST'])
def user_post():
    st = 0
    msg = ""
    uname = ""
    cnt = 0
    act = ""
    file_name = ""
    
    if 'username' in session:
        uname = session['username']

    ff = open("user.txt", "r")
    uname = ff.read()
    ff.close()
    
    cursor = mydb.cursor()
    cursor.execute('SELECT * FROM register WHERE uname = %s', (uname,))
    data = cursor.fetchone()

    pcursor = mydb.cursor()
    pcursor.execute('SELECT * FROM user_post u,register r where u.uname=r.uname && u.status=0 order by u.id desc')
    pdata = pcursor.fetchall()

    pcursor1 = mydb.cursor()
    pcursor1.execute('SELECT count(*) FROM user_post WHERE uname = %s and status=1', (uname,))
    cnt = pcursor1.fetchone()[0]
    print(cnt)
    
    if request.method == 'GET':
        act = request.args.get('act')
        
    if request.method == 'POST':
        post = request.form['message']
        if 'file' not in request.files:
            flash('No file Part')
            return redirect(request.url)
        file = request.files['file']

        mycursor = mydb.cursor()
        mycursor.execute("SELECT max(id)+1 FROM user_post")
        maxid = mycursor.fetchone()[0]
        if maxid is None:
            maxid = 1
            
        if file.filename == '':
            flash('No Select file')
        if file:
            fname = "P" + str(maxid) + file.filename
            file_name = secure_filename(fname)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'] + "/comments/", file_name))
            
        today = date.today()
        rdate = today.strftime("%d-%m-%Y")

        x = 0
        deptype = 0
        f1 = open("static/test.txt", "r")
        dat = f1.read()
        f1.close()
        dat1 = dat.split("|")
        for rd in dat1:
            t1 = post
            t2 = rd.strip()
            if t2 in t1:
                act = "yes"
                st = 1
                x += 1
                break
                
        if st == 1:
            if cnt == 1:
                act = "yes2"
            elif cnt == 2:
                act = "warn"
            elif cnt >= 3:
                pcursor2 = mydb.cursor()
                pcursor2.execute('update register set dstatus=1 where uname = %s', (uname,))
                mydb.commit()
                act = "block"
        else:
            act = "success"

        sql = "INSERT INTO user_post (id,uname,text_post,photo,rdate,status) VALUES(%s,%s,%s,%s,%s,%s)"
        val = (maxid, uname, post, file_name, rdate, st)
        mycursor.execute(sql, val)
        print(sql, val)
        mydb.commit()
        
        return redirect(url_for('user_post', act=act))  
    
    return render_template('user_post.html', msg=msg, data=data, act=act, pdata=pdata)

@app.route('/edit_profile', methods=['GET', 'POST'])
def edit_profile():
    uname = ""
    if 'username' in session:
        uname = session['username']
        print(uname)    
        
    mycursor = mydb.cursor()
    mycursor.execute('SELECT * FROM register WHERE uname = %s', (uname,))
    data = mycursor.fetchone()
    
    if request.method == 'POST':
        name = request.form['name']
        dob = request.form['dob']
        contact = request.form['mobile']
        email = request.form['email']
        location = request.form['location']
        profession = request.form['profession']
        aadhar = request.form['aadhar']
        
        sql = ("update register set name=%s, dob=%s,mobile=%s,email=%s,city=%s,profession=%s,aadhar=%s,status=1 where uname=%s")
        val = (name, dob, contact, email, location, profession, aadhar, uname)
        mycursor.execute(sql, val)
        mydb.commit()
        print(val)
        msg = "success"
        return redirect(url_for('userhome', msg=msg))
        
    return render_template('edit_profile.html', data=data)

@app.route('/change_profile', methods=['GET', 'POST'])
def change_profile():
    uid = ""
    uname = ""
    print(uid)
    
    if 'username' in session:
        uname = session['username']
    print(uname)

    mycursor = mydb.cursor()
    mycursor.execute("SELECT * FROM register where uname=%s", (uname,))
    data = mycursor.fetchone()
    
    if request.method == 'GET':
        act = request.args.get('act')
        uid = request.args.get('uname')
        
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file Part')
            return redirect(request.url)
        file = request.files['file']
        print(file)
        if file.filename == '':
            flash('No Select file')
            return redirect(request.url)
        if file:
            fname = file.filename
            fimg = uname + ".png"
            file_name = secure_filename(fimg)
            print(file_name)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'] + "/photo/", file_name))
            
            mycursor.execute("update register set photo=1 where uname=%s", (uname,))
            mydb.commit()
            msg = "Upload success"
            return redirect(url_for('userhome'))  
    
    return render_template('change_profile.html', data=data)

@app.route('/admin_user_view', methods=['GET', 'POST'])
def admin_user_view():
    cursor = mydb.cursor()
    cursor.execute('SELECT * FROM register where dstatus=0')
    data = cursor.fetchall()
    return render_template('admin_user_view.html', data=data)

@app.route('/prediction', methods=['GET', 'POST'])
def prediction():
    cursor = mydb.cursor()
    cursor.execute('SELECT * FROM register where dstatus=0')
    data = cursor.fetchall()
    cursor.execute('SELECT * FROM register where dstatus=1')
    data2 = cursor.fetchall()

    cursor.execute('SELECT count(*) FROM user_post')
    cnt = cursor.fetchone()[0]

    cursor.execute('SELECT count(*) FROM user_post where status=0')
    cnt2 = cursor.fetchone()[0]

    cursor.execute('SELECT count(*) FROM user_post where status=1')
    cnt3 = cursor.fetchone()[0]

    per_hu = 0
    per_bot = 0

    if cnt2 > 0:
        per_hu = (cnt2 / cnt) * 100
    else:
        per_hu = 0
        
    if cnt3 > 0:
        per_bot = (cnt3 / cnt) * 100
    else:
        per_bot = 0
    
    dat = ['Not Cyberbullying', 'Cyberbullying']
    dat1 = [per_hu, per_bot]
    courses = dat
    values = dat1
      
    fig = plt.figure(figsize=(10, 5))
    plt.bar(courses, values, color='maroon', width=0.4)
    plt.xlabel("Prediction")
    plt.ylabel("Percentage")
    plt.title("")

    fn = "result.png"
    plt.savefig('static/chart/' + fn)
    plt.clf()
    
    return render_template('prediction.html', data=data, data2=data2, fn=fn)

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    msg = ""

    # get the data
    df = pd.read_csv('dataset/cyberbullying_tweets.csv')
    data = []
    # show the top 5 data
    dat = df.head()

    data = []
    for ss in dat.values:
        data.append(ss)

    return render_template('admin.html', msg=msg, data=data)

@app.route('/process1', methods=['GET', 'POST'])
def process1():
    msg = ""

    df = pd.read_csv('dataset/cyberbullying_tweets.csv')

    stemmer = PorterStemmer()

    # FIXED: Use proper STOPWORDS import
    try:
        from wordcloud import STOPWORDS
        stopwords_set = set(STOPWORDS)
        stopwords_set.update(['rt', 'mkr', 'didn', 'bc', 'n', 'm', 
                            'im', 'll', 'y', 've', 'u', 'ur', 'don', 
                            'p', 't', 's', 'aren', 'kp', 'o', 'kat', 
                            'de', 're', 'amp', 'will'])
    except ImportError:
        stopwords_set = set(STOPWORDS)
        stopwords_set.update(['rt', 'mkr', 'didn', 'bc', 'n', 'm', 
                            'im', 'll', 'y', 've', 'u', 'ur', 'don', 
                            'p', 't', 's', 'aren', 'kp', 'o', 'kat', 
                            'de', 're', 'amp', 'will'])

    def lower(text):
        return text.lower()

    def remove_hashtag(text):
        return re.sub(r"#[A-Za-z0-9_]+", ' ', text)

    def remove_twitter(text):
        return re.sub(r'@\S+|https?:\S+|http?:\S+|[^A-Za-z0-9]+', ' ', text)

    def remove_stopwords(text):
        return " ".join([word for word in str(text).split() if word not in stopwords_set])

    def stemming(text):
        return " ".join([stemmer.stem(word) for word in text.split()])

    def cleanTxt(text):
        text = lower(text)
        text = remove_hashtag(text)
        text = remove_twitter(text)
        text = remove_stopwords(text)
        text = stemming(text)
        return text

    # cleaning the text
    df['tweet_clean'] = df['tweet_text'].apply(cleanTxt)

    # show the clean text
    dat = df.head()
    data = []
    for ss in dat.values:
        data.append(ss)

    return render_template('process1.html', data=data)

@app.route('/process11', methods=['GET', 'POST'])
def process11():
    msg = ""
    data = []

    df = pd.read_csv('dataset/cyberbullying_tweets.csv')
    
    stemmer = PorterStemmer()
    
    try:
        from wordcloud import STOPWORDS
        stopwords_set = set(STOPWORDS)
        stopwords_set.update(['rt', 'mkr', 'didn', 'bc', 'n', 'm', 
                            'im', 'll', 'y', 've', 'u', 'ur', 'don', 
                            'p', 't', 's', 'aren', 'kp', 'o', 'kat', 
                            'de', 're', 'amp', 'will'])
    except ImportError:
        stopwords_set = set(STOPWORDS)
        stopwords_set.update(['rt', 'mkr', 'didn', 'bc', 'n', 'm', 
                            'im', 'll', 'y', 've', 'u', 'ur', 'don', 
                            'p', 't', 's', 'aren', 'kp', 'o', 'kat', 
                            'de', 're', 'amp', 'will'])

    def lower(text):
        return text.lower()

    def remove_hashtag(text):
        return re.sub(r"#[A-Za-z0-9_]+", ' ', text)

    def remove_twitter(text):
        return re.sub(r'@\S+|https?:\S+|http?:\S+|[^A-Za-z0-9]+', ' ', text)

    def remove_stopwords(text):
        return " ".join([word for word in str(text).split() if word not in stopwords_set])

    def stemming(text):
        return " ".join([stemmer.stem(word) for word in text.split()])

    def cleanTxt(text):
        text = lower(text)
        text = remove_hashtag(text)
        text = remove_twitter(text)
        text = remove_stopwords(text)
        text = stemming(text)
        return text

    # cleaning the text
    df['tweet_clean'] = df['tweet_text'].apply(cleanTxt)

    # data visualization
    df['tweet_list'] = df['tweet_clean'].apply(lambda x: str(x).split())
    top = Counter([item for sublist in df['tweet_list'] for item in sublist])
    tweet_list1 = pd.DataFrame(top.most_common(20))
    tweet_list1.columns = ['Words', 'Count']

    for ss in tweet_list1.values:
        data.append(ss)

    # splitting the data
    ClassIDMap = {'not_cyberbullying': 1, 'gender': 2, 
                  'religion': 3, 'other_cyberbullying': 4, 
                  'age': 5, 'ethnicity': 6}
    
    corpus, target_labels, target_names = (df['tweet_clean'], 
                                           [ClassIDMap[label] for label in df['cyberbullying_type']], 
                                           df['cyberbullying_type'])

    df_processed = pd.DataFrame({'tweet text': corpus, 'cyberbullying Label': target_labels, 'cyberbulying Name': target_names})

    # Splitting data
    train_corpus, test_corpus, train_label_nums, test_label_nums, train_label_names, test_label_names =\
        train_test_split(np.array(df_processed['tweet text']), np.array(df_processed['cyberbullying Label']),
                         np.array(df_processed['cyberbulying Name']), test_size=0.33, random_state=42)

    train = train_corpus.shape
    test = test_corpus.shape

    dt_clean = []
    try:
        df1 = pd.read_csv('dataset/data.csv')
        n = 0
        i = 1
        for ss8 in df1.values:
            if i <= 20:
                dt_clean.append(ss8)
            i += 1
    except FileNotFoundError:
        print("data.csv file not found")

    return render_template('process11.html', dt_clean=dt_clean, train=train, test=test)

@app.route('/process2', methods=['GET', 'POST'])
def process2():
    msg = ""
    data = []

    df = pd.read_csv('dataset/cyberbullying_tweets.csv')
    
    stemmer = PorterStemmer()
    
    try:
        from wordcloud import STOPWORDS
        stopwords_set = set(STOPWORDS)
        stopwords_set.update(['rt', 'mkr', 'didn', 'bc', 'n', 'm', 
                            'im', 'll', 'y', 've', 'u', 'ur', 'don', 
                            'p', 't', 's', 'aren', 'kp', 'o', 'kat', 
                            'de', 're', 'amp', 'will'])
    except ImportError:
        stopwords_set = set(STOPWORDS)
        stopwords_set.update(['rt', 'mkr', 'didn', 'bc', 'n', 'm', 
                            'im', 'll', 'y', 've', 'u', 'ur', 'don', 
                            'p', 't', 's', 'aren', 'kp', 'o', 'kat', 
                            'de', 're', 'amp', 'will'])

    def lower(text):
        return text.lower()

    def remove_hashtag(text):
        return re.sub(r"#[A-Za-z0-9_]+", ' ', text)

    def remove_twitter(text):
        return re.sub(r'@\S+|https?:\S+|http?:\S+|[^A-Za-z0-9]+', ' ', text)

    def remove_stopwords(text):
        return " ".join([word for word in str(text).split() if word not in stopwords_set])

    def stemming(text):
        return " ".join([stemmer.stem(word) for word in text.split()])

    def cleanTxt(text):
        text = lower(text)
        text = remove_hashtag(text)
        text = remove_twitter(text)
        text = remove_stopwords(text)
        text = stemming(text)
        return text

    # cleaning the text
    df['tweet_clean'] = df['tweet_text'].apply(cleanTxt)

    # data visualization
    df['tweet_list'] = df['tweet_clean'].apply(lambda x: str(x).split())
    top = Counter([item for sublist in df['tweet_list'] for item in sublist])
    tweet_list1 = pd.DataFrame(top.most_common(20))
    tweet_list1.columns = ['Words', 'Count']

    for ss in tweet_list1.values:
        data.append(ss)

    data8 = []
    i = 0
    col = 0
    
    ClassIDMap = {'not_cyberbullying': 1, 'gender': 2, 
                  'religion': 3, 'other_cyberbullying': 4, 
                  'age': 5, 'ethnicity': 6}
    
    corpus, target_labels, target_names = (df['tweet_clean'], 
                                           [ClassIDMap[label] for label in df['cyberbullying_type']], 
                                           df['cyberbullying_type'])

    df_processed = pd.DataFrame({'tweet text': corpus, 'cyberbullying Label': target_labels, 'cyberbulying Name': target_names})

    for ss8 in df_processed.values:
        col = len(ss8)
        data8.append(ss8)
        i += 1
    row = i

    return render_template('process2.html', data=data, data8=data8, row=row, col=col)

@app.route('/classify', methods=['GET', 'POST'])
def classify():
    # Read data from files
    try:
        f1 = open("static/det.txt", "r")
        read1 = f1.read()
        f1.close()
        rdata = read1.split(',')
        v1 = int(rdata[0])
        v2 = int(rdata[1])
    except:
        v1, v2 = 0, 0

    tot = v1 + v2
    dd2 = [v1, v2]
    dd1 = ['Cyberbullying', 'Not Cyberbullying']
    
    doc = dd1
    values = dd2

    data = []
    data1 = []
    data2 = []
    data3 = []
    
    try:
        f11 = open("static/det1.txt", "r")
        rk = f11.read()
        f11.close()
        
        f12 = open("static/det11.txt", "r")
        pk = f12.read()
        f12.close()
        
        pk1 = pk.split('|')
        i = 0
        while i < min(6, len(pk1)):
            if '-' in pk1[i]:
                pkk = pk1[i].split('-')
                if len(pkk) >= 5:
                    pk2 = pkk[:5]
                    data.append(pk2)
            i += 1
            
        if len(pk1) > 6 and '-' in pk1[6]:
            data1 = pk1[6].split('-')
        if len(pk1) > 7 and '-' in pk1[7]:
            data2 = pk1[7].split('-')
        if len(pk1) > 8 and '-' in pk1[8]:
            data3 = pk1[8].split('-')
    except FileNotFoundError:
        print("Data files not found")

    # Create classification chart
    fig = plt.figure(figsize=(12, 8))
    plt.bar(doc, values, color='blue', width=0.2)
    if tot > 0:
        plt.ylim((1, tot))
    plt.xlabel("Class")
    plt.ylabel("Count")
    plt.title("")
    
    fn = "classify.png"
    plt.xticks(rotation=0)
    plt.savefig('static/graph/' + fn)
    plt.clf()

    return render_template('classify.html', v1=v1, v2=v2, data=data, data1=data1, data2=data2, data3=data3)

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.secret_key = os.urandom(12)
    app.run(debug=True, host='0.0.0.0', port=5000)