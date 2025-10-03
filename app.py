import csv
import os
from flask import Flask, render_template, request, redirect, url_for, send_file
from flask_sqlalchemy import SQLAlchemy
import folium

app = Flask(__name__)

# Setup SQLite database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///farmers.db'  # Database file
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Farmer model to store information in the database
class Farmer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    total_land = db.Column(db.String(50))
    primary_occupation = db.Column(db.String(100))

    def __repr__(self):
        return f'<Farmer {self.full_name}>'

# Create the database
with app.app_context():
    db.create_all()

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # Get data from the form
        full_name = request.form["full_name"]
        lat = request.form["latitude"]
        lon = request.form["longitude"]
        total_land = request.form["total_land"]
        primary_occupation = request.form["primary_occupation"]

        # Validate form data
        if not full_name or not lat or not lon or not total_land or not primary_occupation:
            error_message = "All fields are required!"
            return render_template("index.html", error_message=error_message)

        try:
            lat = float(lat)
            lon = float(lon)
        except ValueError:
            error_message = "Latitude and Longitude must be valid numbers!"
            return render_template("index.html", error_message=error_message)

        # Create a new farmer instance
        new_farmer = Farmer(full_name=full_name, latitude=lat, longitude=lon, total_land=total_land, primary_occupation=primary_occupation)

        # Add farmer to the database
        db.session.add(new_farmer)
        db.session.commit()

        return redirect(url_for("index"))

    # Fetch all farmers from the database
    farmers = Farmer.query.all()

    # Create the map centered on Gilgit
    map_center = [35.3, 74.3]  # Gilgit coordinates
    m = folium.Map(location=map_center, zoom_start=7)

    # Add markers for all farmers' locations
    for farmer in farmers:
        folium.Marker(
            [farmer.latitude, farmer.longitude],
            popup=f"<strong>{farmer.full_name}</strong><br>Farm Size: {farmer.total_land}<br>Occupation: {farmer.primary_occupation}",
        ).add_to(m)

    # Render the map as HTML
    map_html = m._repr_html_()

    return render_template("index.html", farmers=farmers, map_html=map_html)

@app.route("/export")
def export_csv():
    # Fetch all farmers from the database
    farmers = Farmer.query.all()

    # Define CSV file path
    csv_file = os.path.join(app.root_path, 'farmers_list.csv')

    # Write farmers data to CSV
    with open(csv_file, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["Farmer Name", "Latitude", "Longitude", "Farm Size", "Primary Occupation"])  # Header row
        for farmer in farmers:
            writer.writerow([farmer.full_name, farmer.latitude, farmer.longitude, farmer.total_land, farmer.primary_occupation])

    # Send the file and then delete it after sending
    response = send_file(csv_file, as_attachment=True)
    os.remove(csv_file)  # Delete the file after sending it
    return response

if __name__ == "__main__":
    app.run(debug=True)
