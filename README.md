<p align="center">
  <img src="https://img.shields.io/badge/AWS-Hybrid%20Serverless-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white"/>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/Flask-Backend-000000?style=for-the-badge&logo=flask&logoColor=white"/>
  <img src="https://img.shields.io/badge/Amazon-Comprehend%20%26%20Translate-232F3E?style=for-the-badge&logo=amazonaws&logoColor=white"/>
</p>

# AWS Hybrid-Serverless ATS CV Application

**AWS Hybrid-Serverless ATS CV Application** is a cloud-native web application built on **AWS** that generates **ATS-friendly CVs** in both **English and Arabic (RTL)** with automatic file downloads, and analyzes CV match scores against job descriptions using **Amazon Comprehend** and **Amazon Translate**. It combines **2x EC2 instances behind an Application Load Balancer (ALB)** inside a custom **VPC** with **Serverless AWS Lambda, API Gateway, DynamoDB, and S3**.

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Architecture](#-architecture)
- [AWS Services](#-aws-services)
- [Project Structure](#-project-structure)
- [Live Demo Screenshots](#-live-demo-screenshots)
- [Deployment Steps (From Scratch)](#-deployment-steps-from-scratch)
  - [Step 1 — Create Custom VPC & Networking](#step-1--create-custom-vpc--networking)
  - [Step 2 — Create Security Groups](#step-2--create-security-groups)
  - [Step 3 — Launch EC2 Instances & Deploy Flask App](#step-3--launch-ec2-instances--deploy-flask-app)
  - [Step 4 — Create Target Group & Application Load Balancer](#step-4--create-target-group--application-load-balancer)
  - [Step 5 — Create S3 Bucket & DynamoDB Table](#step-5--create-s3-bucket--dynamodb-table)
  - [Step 6 — Create IAM Policy & Role](#step-6--create-iam-policy--role)
  - [Step 7 — Create Both Lambda Functions](#step-7--create-both-lambda-functions)
  - [Step 8 — Create & Deploy API Gateway](#step-8--create--deploy-api-gateway)
- [Testing](#-testing)
- [Cost Estimate](#-cost-estimate)
- [Cleanup](#-cleanup)
- [Future Improvements](#-future-improvements)

---

## 🎯 Overview

### ✨ Features

- ✅ **Bilingual CV Generation (EN / AR)** with full **RTL** HTML layout for Arabic and **LTR** layout for English
- ✅ **Smart Translation Handling:** Preserves technical skills in English for Arabic CVs (with a custom `ARABIC_FIXES` dictionary), and translates all fields including `skills` when generating English CVs from Arabic input
- ✅ **Automatic File Download** via S3 Presigned URLs with `ResponseContentDisposition: attachment`
- ✅ **AI-Powered JD Match Analyzer** using **Amazon Comprehend** & **Amazon Translate**
- ✅ **Accurate Keyword Matching:** Custom `STOPWORDS` filtering, `SHORT_TECH_SKILLS` allowance (`ai`, `ml`, `bi`, `go`, `c#`, etc.), and hyphen-aware tokenization (e.g., `scikit-learn`)
- ✅ **High Availability Hybrid Architecture:** 2x EC2 instances behind an Application Load Balancer (ALB) inside a custom VPC

---

## 🏗️ Architecture

![Architecture Diagram 1](images/diagram.png)
![Architecture Diagram 2](images/diagram2.png)

---

## ☁️ AWS Services

| Service                             | Role                                                                                        |
| :---------------------------------- | :------------------------------------------------------------------------------------------ |
| **Amazon VPC**                      | Custom isolated virtual network with Public Subnets, IGW, Route Tables, and Security Groups |
| **Amazon EC2 (x2)**                 | Hosts the Flask web application (`backend/app.py` & `templates/index.html`)                 |
| **Application Load Balancer (ALB)** | Distributes incoming HTTP traffic across both EC2 instances via a Target Group              |
| **Amazon API Gateway**              | REST API exposing Lambda endpoints with CORS enabled                                        |
| **AWS Lambda**                      | Serverless compute for `ats-cv-generator` and `ats-jd-analyzer`                             |
| **Amazon S3**                       | Stores generated `.html` CV files and serves time-limited presigned download URLs           |
| **Amazon DynamoDB**                 | NoSQL storage for CV metadata, content, and match scores                                    |
| **Amazon Translate**                | Translates CV sections and job descriptions between English and Arabic                      |
| **Amazon Comprehend**               | Detects dominant language and extracts key phrases from job descriptions                    |
| **AWS IAM**                         | Least-privilege execution roles and policies for Lambda functions                           |

---

## 📁 Project Structure

```text
AWS-Hybrid-Serverless-ATS-CV-Application/
│
├── backend/
│   └── app.py                     # Flask backend running on EC2 instances
│
├── templates/
│   └── index.html                 # Web UI with auto-download & analyzer integration
│
├── lambda_generator/
│   └── ats-cv-generator.py        # Generates HTML CVs (EN/AR), uploads to S3, saves to DynamoDB
│
├── lambda_analyzer/
│   └── ats-jd-analyzer.py         # Matches CVs against JDs using Comprehend & Translate
│
├── images/                        # Architecture diagrams & AWS setup/demo screenshots (39 files)
│
└── README.md
```

---

## 🖼️ Live Demo Screenshots

### CV Generation (English & Arabic)

|              English Generator               |             Arabic Generator 1              |                Arabic Generator 2                |
| :------------------------------------------: | :-----------------------------------------: | :----------------------------------------------: |
| ![CV Generate EN](images/cv-generate-en.PNG) | ![CV Generate AR](images/CV-Genrate-AR.PNG) | ![CV Generate AR 2](images/CV-Generator-AR2.PNG) |

### Generated CVs Output

|        English CV 1        |         English CV 2          |        Arabic CV 1         |          Arabic CV 2          |
| :------------------------: | :---------------------------: | :------------------------: | :---------------------------: |
| ![CV EN](images/CV-en.PNG) | ![CV EN 2](images/CV-en2.PNG) | ![CV AR](images/CV-AR.PNG) | ![CV AR 2](images/cv-ar2.PNG) |

### Job Description Match Analysis (EN ↔ AR)

|                  EN CV vs EN JD                   |                  EN CV vs AR JD                   |                  AR CV vs EN JD                   |                  AR CV vs AR JD                   |
| :-----------------------------------------------: | :-----------------------------------------------: | :-----------------------------------------------: | :-----------------------------------------------: |
| ![EN vs EN](images/Compare-cv-en-with-job-en.PNG) | ![EN vs AR](images/Compare-cv-en-with-job-ar.PNG) | ![AR vs EN](images/compare-CV-ar-with-job-en.PNG) | ![AR vs AR](images/Compare-cv-ar-with-job-ar.PNG) |

---

## 🚀 Deployment Steps (From Scratch)

### Step 1 — Create Custom VPC & Networking

1. Open **AWS Console → VPC → Your VPCs → Create VPC**
   - Choose **VPC only**
   - **Name tag:** `ats-vpc`
   - **IPv4 CIDR block:** `10.0.0.0/16`
   - Click **Create VPC**
2. Go to **Subnets → Create subnet** and create **2 Public Subnets** in different Availability Zones:
   - **Subnet 1:** `ats-public-1` — CIDR `10.0.1.0/24` (e.g., `us-east-1a`)
   - **Subnet 2:** `ats-public-2` — CIDR `10.0.2.0/24` (e.g., `us-east-1b`)
   - Enable **Auto-assign public IPv4 address** on both subnets
3. Go to **Internet gateways → Create internet gateway**
   - **Name tag:** `ats-igw` → Click **Create**
   - Click **Actions → Attach to VPC** → Select `ats-vpc` → **Attach**
4. Go to **Route tables → Create route table**
   - **Name tag:** `ats-public-rt` → Select `ats-vpc` → **Create**
   - Open **Routes → Edit routes → Add route**:
     - **Destination:** `0.0.0.0/0`
     - **Target:** Internet Gateway → `ats-igw`
     - Click **Save changes**
   - Open **Subnet associations → Edit subnet associations** → Select `ats-public-1` and `ats-public-2` → **Save**

|          VPC           |            Subnets             |    Internet Gateway    |              Attach IGW              |
| :--------------------: | :----------------------------: | :--------------------: | :----------------------------------: |
| ![VPC](images/VPC.PNG) | ![Subnets](images/subnets.PNG) | ![IGW](images/igw.PNG) | ![Attach IGW](images/attach-igw.PNG) |

|              Route Table               |              Edit Routes               |         Subnet Associations          |
| :------------------------------------: | :------------------------------------: | :----------------------------------: |
| ![Route Table](images/route-table.PNG) | ![Edit Routes](images/edit-routes.PNG) | ![Subnet Ass](images/Subnet-ass.PNG) |

---

### Step 2 — Create Security Groups

1. **ALB Security Group (`ats-alb-sg`):**
   - **VPC:** `ats-vpc`
   - **Inbound rules:**
     - `HTTP` (Port `80`) from `0.0.0.0/0`
2. **EC2 Security Group (`ats-ec2-sg`):**
   - **VPC:** `ats-vpc`
   - **Inbound rules:**
     - `Custom TCP` (Port `5000` or `80` depending on your Flask port) from **Source:** `ats-alb-sg`
     - `SSH` (Port `22`) from **My IP**

|         ALB Security Group          |         EC2 Security Group          |
| :---------------------------------: | :---------------------------------: |
| ![SG ALB](images/Sec-group-alb.PNG) | ![SG EC2](images/sec-group-ec2.PNG) |

---

### Step 3 — Launch EC2 Instances & Deploy Flask App

1. Launch **2 Amazon Linux 2023 EC2 instances** (`ats-ec2-1` in `ats-public-1`, `ats-ec2-2` in `ats-public-2`):
   - **Instance type:** `t2.micro` or `t3.micro`
   - **Network:** `ats-vpc` with **Auto-assign public IP: Enable**
   - **Security group:** `ats-ec2-sg`
2. Connect via SSH to **both** instances and set up the Flask application:
   ```bash
   sudo dnf update -y
   sudo dnf install python3 python3-pip -y
   mkdir -p /home/ec2-user/ats-app/templates
   cd /home/ec2-user/ats-app
   pip3 install flask requests
   ```
3. Upload `backend/app.py` to `/home/ec2-user/ats-app/app.py` and `templates/index.html` to `/home/ec2-user/ats-app/templates/index.html`.
4. After any update to the template or backend, restart the service:
   ```bash
   sudo systemctl restart ats-app
   ```

---

### Step 4 — Create Target Group & Application Load Balancer

1. Open **EC2 → Target Groups → Create target group**:
   - **Target type:** Instances
   - **Name:** `ats-tg`
   - **Protocol / Port:** `HTTP` / `5000` (or your Flask port)
   - **VPC:** `ats-vpc`
   - **Health check path:** `/`
   - Register **both** `ats-ec2-1` and `ats-ec2-2` → **Include as pending below** → **Create**
2. Open **EC2 → Load Balancers → Create Load Balancer → Application Load Balancer**:
   - **Name:** `ats-alb`
   - **Scheme:** Internet-facing
   - **VPC:** `ats-vpc` → Select both `ats-public-1` and `ats-public-2`
   - **Security group:** `ats-alb-sg`
   - **Listener:** `HTTP:80` → Forward to `ats-tg`
   - Click **Create load balancer**

|     EC2 Instances      |               Target Group               |              Register Targets               |          ALB           |
| :--------------------: | :--------------------------------------: | :-----------------------------------------: | :--------------------: |
| ![EC2](images/ec2.PNG) | ![Target Group](images/Target-group.PNG) | ![Register Targets](images/reg-targets.PNG) | ![ALB](images/alb.PNG) |

---

### Step 5 — Create S3 Bucket & DynamoDB Table

1. **Amazon S3:**
   - Open **S3 → Create bucket**
   - **Bucket name:** `ats-cv-bucket-<YOUR_ACCOUNT_ID>`
   - **Block all public access:** Keep **Enabled** (files are accessed securely via Presigned URLs)
   - Click **Create bucket**
2. **Amazon DynamoDB:**
   - Open **DynamoDB → Tables → Create table**
   - **Table name:** `ats-cvs`
   - **Partition key:** `cv_id` (`String`)
   - **Capacity mode:** On-demand
   - Click **Create table** and wait until Status is **Active**

|      Amazon S3       |         Amazon DynamoDB          |
| :------------------: | :------------------------------: |
| ![S3](images/s3.PNG) | ![DynamoDB](images/dynamodb.PNG) |

---

### Step 6 — Create IAM Policy & Role

1. Open **IAM → Policies → Create policy → JSON tab** and paste:
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": [
           "logs:CreateLogGroup",
           "logs:CreateLogStream",
           "logs:PutLogEvents"
         ],
         "Resource": "*"
       },
       {
         "Effect": "Allow",
         "Action": ["s3:PutObject", "s3:GetObject"],
         "Resource": "arn:aws:s3:::YOUR-BUCKET-NAME/*"
       },
       {
         "Effect": "Allow",
         "Action": [
           "dynamodb:PutItem",
           "dynamodb:GetItem",
           "dynamodb:UpdateItem"
         ],
         "Resource": "arn:aws:dynamodb:*:*:table/ats-cvs"
       },
       {
         "Effect": "Allow",
         "Action": [
           "translate:TranslateText",
           "comprehend:DetectDominantLanguage",
           "comprehend:DetectKeyPhrases"
         ],
         "Resource": "*"
       }
     ]
   }
   ```

   - Name the policy `ats-lambda-policy` → **Create policy**.
2. Open **IAM → Roles → Create role**:
   - **Trusted entity:** AWS service → **Lambda**
   - Attach `ats-lambda-policy`
   - **Role name:** `ats-lambda-role` → **Create role**.

|         IAM Role         |           IAM Permissions            |
| :----------------------: | :----------------------------------: |
| ![Role](images/role.PNG) | ![Permission](images/premission.PNG) |

---

### Step 7 — Create Both Lambda Functions

1. **Function 1: `ats-cv-generator`**
   - Runtime: **Python 3.12** | Execution role: **`ats-lambda-role`**
   - Paste the code from `lambda_generator/ats-cv-generator.py` → click **Deploy**
   - **Configuration → Environment variables:**
     | Key | Value |
     | :--- | :--- |
     | `BUCKET_NAME` | your S3 bucket name |
     | `TABLE_NAME` | `ats-cvs` |
   - **General configuration → Timeout:** `0 min 30 sec`

2. **Function 2: `ats-jd-analyzer`**
   - Runtime: **Python 3.12** | Execution role: **`ats-lambda-role`**
   - Paste the code from `lambda_analyzer/ats-jd-analyzer.py` → click **Deploy**
   - **Configuration → Environment variables:**
     | Key | Value |
     | :--- | :--- |
     | `TABLE_NAME` | `ats-cvs` |
   - **General configuration → Timeout:** `0 min 30 sec`

|       Lambda Overview        |               Lambda Code               |           Environment Variables            |            General Configuration             |
| :--------------------------: | :-------------------------------------: | :----------------------------------------: | :------------------------------------------: |
| ![Lambda](images/lambda.PNG) | ![Lambda Code](images/lambda-code1.PNG) | ![Env Vars](images/envirment-variable.PNG) | ![General Config](images/General-config.PNG) |

---

### Step 8 — Create & Deploy API Gateway

1. Open **API Gateway → Create API → REST API → Build**
   - **API name:** `ats-api` → **Create API**
2. Create **`POST /generate-cv`**:
   - **Create Resource:** `generate-cv`
   - **Create Method:** `POST` → Integration type: **Lambda Function** → Enable **Use Lambda Proxy integration** → Select **`ats-cv-generator`**
   - Click **Enable CORS**
3. Create **`POST /analyze-cv`**:
   - **Create Resource:** `analyze-cv`
   - **Create Method:** `POST` → Integration type: **Lambda Function** → Enable **Use Lambda Proxy integration** → Select **`ats-jd-analyzer`**
   - Click **Enable CORS**
4. Click **Deploy API → New Stage (`prod`) → Deploy**
   - Copy the **Invoke URL** and update your Flask backend (`backend/app.py`) if needed.

|      API Gateway       |            Resources             |           Methods            |           CORS           |              API Deploy              |
| :--------------------: | :------------------------------: | :--------------------------: | :----------------------: | :----------------------------------: |
| ![API](images/api.PNG) | ![Resource](images/resource.PNG) | ![Method](images/Method.PNG) | ![CORS](images/Cors.PNG) | ![API Deploy](images/api-deploy.PNG) |
