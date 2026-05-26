Amir's Bank Project

A small banking web application built for learning backend development, containerization, and Kubernetes deployment concepts.
The application demonstrates a simple banking system that allows users to:
create accounts,
log in,
deposit money,
withdraw money,
and store account data persistently in PostgreSQL.
________________________________________
The project was built using:
Python
Flask
PostgreSQL
Docker
Kubernetes
HTML
________________________________________
Project Goals
This project was created as a learning project in order to practice:
backend web development,
database communication,
Docker containerization,
Kubernetes deployments,
persistent storage management,
and infrastructure organization.
________________________________________
Requirements
To run the project locally, the following tools are required:
Docker
Kubernetes cluster
kubectl
Git
________________________________________
You can run it by:
1. Clone the Repository
2. build the image amirgablinger/bankv1
3. Apply the Kubernetes Files
4. now it will run localy in amir-app


Bank.py
Bank.py is the main backend file of the project.
It contains the Flask application logic, database communication functions, and route handling for the banking web application.
The application mainly uses:
•	Flask — to create the web application, manage routes, sessions, and user interaction. 
•	psycopg2 — to communicate with the PostgreSQL database. 
Database Connection
The get_connection() function creates a connection to the PostgreSQL database using:
psycopg2.connect()
The database credentials are injected through environment variables:
•	POSTGRES_HOST 
•	POSTGRES_DB 
•	POSTGRES_USER 
•	POSTGRES_PASSWORD 
Using environment variables makes the application more portable and secure, especially when running inside Docker containers and Kubernetes deployments.
________________________________________
Database Startup Retry Logic
Containerized applications may start before the database is fully ready.
To solve this, the application retries the database connection multiple times using a for loop. Inside this loop, the application attempts to connect to PostgreSQL and initialize the required table.
This helps prevent the Flask container from crashing if the PostgreSQL container is still starting up.
________________________________________
Automatic Table Creation
During startup, the application executes:
CREATE TABLE IF NOT EXISTS accounts
This automatically creates the accounts table if it doesn’t already exist.
This is especially useful together with Kubernetes Persistent Volumes, because containers can be deleted or restarted, but the database data can persist between deployments. 
________________________________________
Flask Routes and Sessions
The application uses Flask routes to manage navigation between pages such as:
•	login, 
•	signup, 
•	account management, 
•	logout. 
Flask sessions are used to keep users logged in between requests.
Example:
session["username"] = username
Sessions is a command to store data in a small amount stored between requests to check if the user is logged in. It is useful because with it the user doesn’t need to enter its credentials after every page request.
________________________________________
GET and POST Requests
The project uses the core Flask concepts of GET and POST requests to display and submit information.
This allows communication between the HTML frontend and the Flask backend.
________________________________________
Separation of Logic
Functions such as:
•	deposit() 
•	withdraw() 
•	check_user() 
•	create_user() 
separate database operations from route handling logic, for clarity.
________________________________________
Dockerfile
The Dockerfile is responsible for building the Flask application container.
It creates a lightweight Python environment that contains:
the application source code,
Python dependencies,
and the startup command required to run the Flask application.
________________________________________
The requirements.txt file is copied before the rest of the application source code in order to take advantage of Docker layer caching.
This improves rebuild speed because Docker does not need to reinstall dependencies unless the requirements file changes.
Finally, the container starts the Flask application using:
CMD ["python", "Bank.py"]
________________________________________
docker-compose.yaml
The docker-compose.yaml file is used to run the full application stack locally using multiple containers.
The project contains:
a Flask application container,
and a PostgreSQL database container.
Docker Compose automatically creates a shared network between the containers, allowing them to communicate with each other.
________________________________________
Database Configuration
The compose file defines the database credentials and initial database name using environment variables.
These variables are later used by the Flask application to connect to PostgreSQL.
________________________________________
Persistent Storage
volumes:
  - db_data:/var/lib/postgresql
This creates persistent storage for the PostgreSQL database.
This ensures that database data survives even if the container is removed or restarted.
________________________________________
Container Dependency
depends_on:
  - db
This ensures that the database container starts before the Flask application container.
Local Development Purpose
________________________________________
Docker Compose makes it possible to run the complete application locally with a single command, while automatically managing:
•	container networking,
•	service startup,
•	persistent storage,
•	and port mapping.
________________________________________
bank-deployment.yaml
This file creates a Kubernetes Deployment for the Flask banking application.
The deployment is responsible for:
creating application Pods,
managing container lifecycle,
and ensuring the application stays running.
________________________________________
bank-service.yaml
This file creates a Kubernetes Service that exposes the Flask application inside the cluster.
________________________________________
ingress.yaml
This file creates a Kubernetes Ingress resource.
The Ingress provides HTTP routing and allows external access to the application
using a hostname instead of directly accessing a NodePort.
________________________________________
postgres-configmap.yaml
This file creates a Kubernetes ConfigMap for PostgreSQL configuration values.
Database Configuration
The ConfigMap stores:
database name - POSTGRES_DB: Bank_accounts
database username - POSTGRES_USER: postgres
database host - POSTGRES_HOST: db
These variables are injected into the Flask application container and are later used
by the get_connection() function inside Bank.py
________________________________________
postgres-deployment.yaml
This file creates a Kubernetes Deployment for the PostgreSQL database container.
The PostgreSQL container loads environment variables from:
postgres-config ConfigMap
postgres-secret Secret
This separates configuration and credentials from the application code and deployment configuration.
volumeMounts:
The deployment mounts persistent storage into:
persistentVolumeClaim:
  claimName: postgres-pvc
Connects the PostgreSQL container to the PersistentVolumeClaim resource.
This ensures that database data survives even if the PostgreSQL Pod is restarted or recreated.
________________________________________
postgres-pvc.yaml
This file creates a Kubernetes PersistentVolumeClaim
With it data remains stored even if the container or Pod is recreated.
________________________________________
postgres-secret.yaml
POSTGRES_PASSWORD: MjAwMw==
The PostgreSQL password is stored in Base64-encoded format
________________________________________
postgres-service.yaml
The Service is named db, which allows other containers inside the cluster to connect to PostgreSQL
