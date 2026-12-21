"""Draws report/architecture.png (Figure 1)."""
import math
from PIL import Image, ImageDraw, ImageFont

W, H = 2150, 1240
im = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(im)
f = ImageFont.truetype("arialbd.ttf", 26)
fs = ImageFont.truetype("arial.ttf", 21)
ft = ImageFont.truetype("arialbd.ttf", 24)


def box(x, y, w, h, title, sub="", fill="#DCE6F2", outline="#1F3A5F"):
    d.rounded_rectangle([x, y, x + w, y + h], 14, fill=fill, outline=outline, width=3)
    d.text((x + w / 2, y + h / 2 - (13 if sub else 0)), title, font=f, fill="#111", anchor="mm")
    if sub:
        d.text((x + w / 2, y + h / 2 + 18), sub, font=fs, fill="#333", anchor="mm")


def arrow(p1, p2, color="#333", lw=3):
    d.line([p1, p2], fill=color, width=lw)
    a = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    d.polygon([p2, (p2[0] - 18 * math.cos(a - 0.4), p2[1] - 18 * math.sin(a - 0.4)),
               (p2[0] - 18 * math.cos(a + 0.4), p2[1] - 18 * math.sin(a + 0.4))], fill=color)


def label(x, y, text, color="#224"):
    tw = d.textlength(text, font=fs)
    d.rectangle([x - tw / 2 - 4, y - 13, x + tw / 2 + 4, y + 13], fill="white")
    d.text((x, y), text, font=fs, fill=color, anchor="mm")


# ---- outside AWS (left column)
box(30, 80, 230, 90, "Developer", "git push")
box(30, 300, 230, 100, "GitHub repo", "webhook + secret", "#E8F0E0")
box(30, 560, 230, 100, "DockerHub", "tag = build no.", "#E8F0E0")
box(30, 900, 230, 90, "Browser", "owner IP only")
arrow((145, 170), (145, 300)); label(145, 235, "push")

# ---- EC2
d.rounded_rectangle([300, 20, 2130, 1225], 22, outline="#E07B00", width=4)
d.text((1215, 48), "AWS EC2 m7i-flex.large · Ubuntu 24.04 · ap-southeast-2 · Elastic IP 13.236.213.247",
       font=ft, fill="#B35F00", anchor="mm")
box(340, 90, 330, 120, "Jenkins :8080", "8 stages · 1 executor", "#FFF2CC")
box(340, 250, 330, 100, "Docker Engine", "Docker build agent, images", "#FFF2CC")
box(340, 390, 330, 110, "Compose test copy", "app + Selenium Chrome", "#FFF2CC")
box(340, 890, 330, 100, "nginx", ":80  :3000  :9090", "#F2F2F2")
box(340, 1060, 330, 110, "Locust", "runs on the EC2 host", "#F2F2F2")
arrow((260, 330), (340, 160)); label(285, 245, "webhook")
arrow((505, 210), (505, 250))
arrow((505, 350), (505, 390))
arrow((340, 330), (260, 590)); label(300, 520, "push")
arrow((260, 945), (340, 940))

# ---- Minikube
d.rounded_rectangle([720, 80, 2100, 1205], 18, fill="#F7FAFF", outline="#326CE5", width=3)
d.text((1410, 110), "Minikube (Kubernetes v1.37.0, containerd runtime)", font=ft, fill="#326CE5", anchor="mm")
arrow((670, 150), (720, 150)); label(695, 125, "kubectl/helm")
arrow((260, 610), (720, 610)); label(490, 590, "pull image :<build no.>")

# app namespace
d.rounded_rectangle([745, 145, 1640, 960], 14, outline="#326CE5", width=2)
d.text((1192, 170), "namespace: microservices", font=fs, fill="#326CE5", anchor="mm")
box(755, 480, 295, 115, "frontend", "NodePort 30080 · HPA 2–4")
box(1120, 210, 250, 95, "user-service", ":5001")
box(1120, 490, 250, 95, "order-service", ":5003")
box(1105, 770, 280, 95, "product-service", ":5002 · HPA 2–5")
box(1440, 470, 180, 135, "PostgreSQL", "PV / PVC", "#E8F0E0")
arrow((1050, 505), (1120, 280))       # frontend -> user
arrow((1050, 537), (1120, 537))       # frontend -> order
arrow((1050, 570), (1120, 800))       # frontend -> product
arrow((1245, 490), (1245, 305), "#B03030")   # order -> user
arrow((1245, 585), (1245, 770), "#B03030")   # order -> product
label(1245, 400, "order → user", "#B03030")
label(1245, 680, "order → product", "#B03030")
arrow((1370, 260), (1470, 470))       # user -> postgres
arrow((1370, 537), (1440, 537))       # order -> postgres
arrow((1385, 815), (1470, 605))       # product -> postgres
d.text((1192, 915), "every app pod: /health + /metrics · preStop drain", font=fs, fill="#333", anchor="mm")
arrow((670, 930), (790, 595), "#777")   # nginx -> frontend
arrow((670, 1100), (830, 595), "#777")  # locust -> frontend
label(760, 1020, "Locust → :30080", "#555")

# monitoring namespace
d.rounded_rectangle([1665, 145, 2080, 960], 14, outline="#326CE5", width=2)
d.text((1872, 170), "namespace: monitoring", font=fs, fill="#326CE5", anchor="mm")
box(1690, 210, 365, 95, "Prometheus", "NodePort 30900", "#FCE4D6")
box(1690, 350, 365, 95, "Grafana", "NodePort 30300", "#FCE4D6")
box(1690, 490, 365, 95, "kube-state-metrics", "replicas, restarts, HPA", "#FCE4D6")
box(1690, 630, 365, 95, "node-exporter", "node metrics", "#FCE4D6")
arrow((1872, 350), (1872, 305))
arrow((1690, 258), (1640, 258), "#A0522D")
label(1872, 790, "Prometheus scrapes app /metrics,", "#333")
label(1872, 818, "kube-state-metrics and cAdvisor", "#333")
box(1690, 1010, 365, 95, "metrics-server", "kube-system · feeds both HPAs", "#FCE4D6")
d.text((1192, 1080), "Rolling updates: maxSurge 1 / maxUnavailable 0 · CPU requests and limits on every pod",
       font=fs, fill="#333", anchor="mm")
im.save("report/architecture.png")
print("saved")
