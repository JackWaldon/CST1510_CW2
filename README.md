# Anime Database and Tracker

## What it does
My code when run is a site that can be used to look up, track and reiveiw anime. When you first load it up you are greeted with a log in / create an account page. After navigating that you can choose between 3 pages. Browse, watchlist and Dashboard.

## Technologies
Python - The language of code I used.
Streamlit - The website I used to deploy my code into a website.
SQLite - Used to store datasets in files without using a server to run.
Bcrypt - a password hashing function
Pandas - Used to load and clean CSV data
Plotly - used to create the interactive dashboard charts

## Dataset
the data set I used was made by Ramazan Turan and was downloaded from Kaggle.
The file is animes.csv with a size of over 20,237 anime.
link to Kaggle - https://www.kaggle.com/datasets/ramazanturann/user-animelist-dataset
Licence - [Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)](https://creativecommons.org/licenses/by-nc/4.0/)




## Project structure
main.py - the entry point, login screen and page navigation
authentication.py - hashing, registering, logging in
database.py - the AnimeDatabase class, all SQL
models.py - the Anime, User, WatchlistEntry, Watchlist and Statistics classes
data_loader.py - loading and cleaning the CSV
browse.py, watchlist.py, dashboard.py: the three pages
tests.py - runs my 31 tests
requirements.txt - lists all python libiraies needed to be downloaded for the code to work
.gitignore - communitates with the git in which files to leave out of GitHub.
data - holds the data source: animes.csv

## How to run locally
From download, to run the site localy these are the steps:
Download and unzip,
Create Virtual enviroment, (python -m venv venv)
Active Virtual enviroment, (venv\Scripts\Activate.ps1)
instal all requirements, (pip install -r requirements.txt)
run the main.py through streamlit, (streamlit run main.py)


## How to run the tests
run 'python -m unittest tests -v' which will output tall the tests

## Security
Password hashing with bcrypt as well as SQL placeholders to prevent injection attacks.

## Known limitations
Refreshing can cause the user to be logged out of the code.
Streamlit Community Cloud is limmited and temporary so accounts maybe lost.

## AI usage
I used AI in the planning the code, debugging the code and in help with laying out what to write, basically as frame work.