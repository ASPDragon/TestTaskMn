#include "mainwindow.hpp"
#include "ui_mainwindow.h"
#include <QNetworkRequest>
#include <QNetworkReply>
#include <QJsonObject>
#include <QJsonDocument>
#include <QDebug>
#include <QNetworkCookie>
#include <QJsonArray>

MainWindow::MainWindow(QWidget *parent)
    : QMainWindow(parent)
    , ui(new Ui::MainWindow)
    , networkManager(new QNetworkAccessManager(this))
{
    ui->setupUi(this);

    connect(networkManager, &QNetworkAccessManager::finished,
            this, &MainWindow::onReplyFinished);

    // Step 1: Fetch items + CSRF token
    QNetworkRequest getRequest(QUrl("http://localhost:8000/items/"));
    networkManager->get(getRequest);
}

MainWindow::~MainWindow()
{
    delete ui;
}

void MainWindow::on_addItemPushButton_clicked()
{
    QString text = ui->lineEdit->text();
    if (!text.isEmpty()) {
        ui->listWidget->addItem(text);
        ui->lineEdit->clear();

        if (csrfToken.isEmpty()) {
            qDebug() << "No CSRF token yet, skipping POST.";
            return;
        }

        QUrl url("http://localhost:8000/items/");
        QNetworkRequest request(url);
        request.setHeader(QNetworkRequest::ContentTypeHeader, "application/json");

        // Send CSRF token
        QByteArray cookieHeader = "csrftoken=" + csrfToken.toUtf8();
        request.setRawHeader("Cookie", cookieHeader);
        request.setRawHeader("X-CSRFToken", csrfToken.toUtf8());

        QJsonObject json;
        json["value"] = text;
        QJsonDocument doc(json);

        networkManager->post(request, doc.toJson());
    }
}

void MainWindow::onReplyFinished(QNetworkReply *reply)
{
    if (reply->error() == QNetworkReply::NoError) {
        QByteArray response = reply->readAll();
        qDebug() << "Server reply:" << response;

        // Step 2: Extract CSRF token if present
        QVariant cookieHeader = reply->header(QNetworkRequest::SetCookieHeader);
        if (cookieHeader.isValid()) {
            QList<QNetworkCookie> cookies = cookieHeader.value<QList<QNetworkCookie>>();
            for (const QNetworkCookie &cookie : cookies) {
                if (cookie.name() == "csrftoken") {
                    csrfToken = QString(cookie.value());
                    qDebug() << "Got CSRF token:" << csrfToken;
                }
            }
        }

        // Optional: populate QListWidget on GET
        QJsonDocument doc = QJsonDocument::fromJson(response);
        if (doc.isArray()) {
            ui->listWidget->clear();
            for (auto v : doc.array()) {
                ui->listWidget->addItem(v.toObject()["value"].toString());
            }
        }

    } else {
        qDebug() << "Error:" << reply->errorString();
    }
    reply->deleteLater();
}
