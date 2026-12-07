from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import date
from fastapi.responses import FileResponse
import os
import csv
import io
import tempfile
from docx import Document
from openpyxl import Workbook
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle

app = FastAPI(title="Учет договоров сервисной компании")

# --- НАСТРОЙКИ ПОДКЛЮЧЕНИЯ К БД ---
DB_CONFIG = {
    "dbname": "UP01_user№09",  
    "user": "user_isp231_09", 
    "password": "38591e8632f3",  
    "host": "10.115.0.125",
    "port": "5433"
}

def get_db_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"Ошибка подключения к БД: {e}")
        raise HTTPException(status_code=500, detail="Ошибка подключения к БД")

# --- МОДЕЛИ ДАННЫХ ---
class Counterparty(BaseModel):
    name: str
    inn: Optional[str] = None
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None

class Contract(BaseModel):
    contract_number: str
    counterparty_id: int
    subject: str
    total_amount: float
    sign_date: date
    start_date: date
    end_date: date
    status: str

class WorkStage(BaseModel):
    contract_id: int
    stage_name: str
    planned_cost: float
    deadline: date
    actual_completion_date: Optional[date] = None
    status: str

# ==========================================
# API ДЛЯ КОНТРАГЕНТОВ
# ==========================================
@app.get("/counterparties")
def get_counterparties():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM counterparties ORDER BY id;")
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

@app.post("/counterparties")
def create_counterparty(item: Counterparty):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO counterparties (name, inn, contact_person, phone, email, address) 
           VALUES (%s, %s, %s, %s, %s, %s) RETURNING id;""",
        (item.name, item.inn, item.contact_person, item.phone, item.email, item.address)
    )
    new_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return {"id": new_id, "message": "Контрагент добавлен"}

@app.put("/counterparties/{id}")
def update_counterparty(id: int, item: Counterparty):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """UPDATE counterparties SET name=%s, inn=%s, contact_person=%s, phone=%s, email=%s, address=%s 
           WHERE id=%s RETURNING id;""",
        (item.name, item.inn, item.contact_person, item.phone, item.email, item.address, id)
    )
    updated = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if not updated:
        raise HTTPException(status_code=404, detail="Контрагент не найден")
    return {"message": "Контрагент обновлен"}

@app.delete("/counterparties/{id}")
def delete_counterparty(id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM counterparties WHERE id=%s RETURNING id;", (id,))
        deleted = cur.fetchone()
        conn.commit()
    except psycopg2.errors.ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Нельзя удалить контрагента, так как у него есть договоры")
    finally:
        cur.close()
        conn.close()
    if not deleted:
        raise HTTPException(status_code=404, detail="Контрагент не найден")
    return {"message": "Контрагент удален"}

# ==========================================
# API ДЛЯ ДОГОВОРОВ
# ==========================================
@app.get("/contracts")
def get_contracts():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    query = """
        SELECT c.id, c.contract_number, c.counterparty_id, cp.name AS counterparty_name,
               c.subject, c.total_amount, c.sign_date, c.start_date, c.end_date, c.status
        FROM contracts c
        JOIN counterparties cp ON c.counterparty_id = cp.id
        ORDER BY c.id;
    """
    cur.execute(query)
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

@app.post("/contracts")
def create_contract(item: Contract):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO contracts (contract_number, counterparty_id, subject, total_amount, sign_date, start_date, end_date, status) 
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id;""",
        (item.contract_number, item.counterparty_id, item.subject, item.total_amount, 
         item.sign_date, item.start_date, item.end_date, item.status)
    )
    new_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return {"id": new_id, "message": "Договор добавлен"}

@app.put("/contracts/{id}")
def update_contract(id: int, item: Contract):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """UPDATE contracts SET contract_number=%s, counterparty_id=%s, subject=%s, total_amount=%s, 
           sign_date=%s, start_date=%s, end_date=%s, status=%s WHERE id=%s RETURNING id;""",
        (item.contract_number, item.counterparty_id, item.subject, item.total_amount, 
         item.sign_date, item.start_date, item.end_date, item.status, id)
    )
    updated = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if not updated:
        raise HTTPException(status_code=404, detail="Договор не найден")
    return {"message": "Договор обновлен"}

@app.delete("/contracts/{id}")
def delete_contract(id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM contracts WHERE id=%s RETURNING id;", (id,))
        deleted = cur.fetchone()
        conn.commit()
    except psycopg2.errors.ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Нельзя удалить договор, так как у него есть этапы работ")
    finally:
        cur.close()
        conn.close()
    if not deleted:
        raise HTTPException(status_code=404, detail="Договор не найден")
    return {"message": "Договор удален"}

# ==========================================
# API ДЛЯ ЭТАПОВ РАБОТ
# ==========================================
@app.get("/stages")
def get_stages():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    query = """
        SELECT ws.id, ws.contract_id, c.contract_number, ws.stage_name, 
               ws.planned_cost, ws.deadline, ws.actual_completion_date, ws.status
        FROM work_stages ws
        JOIN contracts c ON ws.contract_id = c.id
        ORDER BY ws.id;
    """
    cur.execute(query)
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

@app.post("/stages")
def create_stage(item: WorkStage):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO work_stages (contract_id, stage_name, planned_cost, deadline, actual_completion_date, status) 
           VALUES (%s, %s, %s, %s, %s, %s) RETURNING id;""",
        (item.contract_id, item.stage_name, item.planned_cost, item.deadline, 
         item.actual_completion_date, item.status)
    )
    new_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return {"id": new_id, "message": "Этап добавлен"}

@app.put("/stages/{id}")
def update_stage(id: int, item: WorkStage):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """UPDATE work_stages SET contract_id=%s, stage_name=%s, planned_cost=%s, deadline=%s, 
           actual_completion_date=%s, status=%s WHERE id=%s RETURNING id;""",
        (item.contract_id, item.stage_name, item.planned_cost, item.deadline, 
         item.actual_completion_date, item.status, id)
    )
    updated = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if not updated:
        raise HTTPException(status_code=404, detail="Этап не найден")
    return {"message": "Этап обновлен"}

@app.delete("/stages/{id}")
def delete_stage(id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM work_stages WHERE id=%s RETURNING id;", (id,))
    deleted = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if not deleted:
        raise HTTPException(status_code=404, detail="Этап не найден")
    return {"message": "Этап удален"}

# ==========================================
# ЭКСПОРТ В ФАЙЛЫ И ИМПОРТ CSV
# ==========================================
@app.get("/export/contract/{contract_id}/docx")
def export_contract_docx(contract_id: int):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("""
        SELECT c.*, cp.name AS counterparty_name, cp.inn AS counterparty_inn 
        FROM contracts c JOIN counterparties cp ON c.counterparty_id = cp.id 
        WHERE c.id = %s
    """, (contract_id,))
    contract = cur.fetchone()
    cur.close()
    conn.close()

    if not contract:
        raise HTTPException(status_code=404, detail="Договор не найден")

    doc = Document()
    doc.add_heading('ДОГОВОР НА ОКАЗАНИЕ УСЛУГ', 0)
    doc.add_paragraph(f"№ {contract['contract_number']} от {contract['sign_date']}")
    doc.add_paragraph(f"Исполнитель: Сервисная компания 'СЕРВИС'")
    doc.add_paragraph(f"Заказчик: {contract['counterparty_name']} (ИНН: {contract['counterparty_inn']})")
    doc.add_heading('1. Предмет договора', level=1)
    doc.add_paragraph(f"Исполнитель обязуется оказать услуги: {contract['subject']}")
    doc.add_paragraph(f"Общая стоимость работ составляет: {contract['total_amount']} руб.")
    doc.add_heading('2. Сроки выполнения', level=1)
    doc.add_paragraph(f"Начало работ: {contract['start_date']}")
    doc.add_paragraph(f"Окончание работ: {contract['end_date']}")
    doc.add_paragraph("\n\nПодписи сторон:")
    doc.add_paragraph("Исполнитель: _________________")
    doc.add_paragraph(f"Заказчик: _________________ / {contract['counterparty_name']} /")

    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".docx")
    doc.save(temp_file.name)
    return FileResponse(temp_file.name, filename=f"Договор_{contract['contract_number']}.docx", media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

@app.get("/export/contracts/xlsx")
def export_contracts_xlsx():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("""
        SELECT c.id, c.contract_number, cp.name AS counterparty, c.subject, c.total_amount, c.status 
        FROM contracts c JOIN counterparties cp ON c.counterparty_id = cp.id ORDER BY c.id
    """)
    contracts = cur.fetchall()
    cur.close()
    conn.close()

    wb = Workbook()
    ws = wb.active
    ws.title = "Реестр договоров"
    headers = ["ID", "Номер договора", "Контрагент", "Предмет", "Сумма", "Статус"]
    ws.append(headers)
    for c in contracts:
        ws.append([c['id'], c['contract_number'], c['counterparty'], c['subject'], c['total_amount'], c['status']])

    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
    wb.save(temp_file.name)
    return FileResponse(temp_file.name, filename="Реестр_договоров.xlsx", media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.get("/export/stage/{stage_id}/pdf")
def export_stage_pdf(stage_id: int):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("""
        SELECT ws.*, c.contract_number, cp.name AS counterparty_name 
        FROM work_stages ws 
        JOIN contracts c ON ws.contract_id = c.id 
        JOIN counterparties cp ON c.counterparty_id = cp.id 
        WHERE ws.id = %s
    """, (stage_id,))
    stage = cur.fetchone()
    cur.close()
    conn.close()

    if not stage:
        raise HTTPException(status_code=404, detail="Этап не найден")

    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    doc = SimpleDocTemplate(temp_file.name, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    elements.append(Paragraph(f"АКТ ВЫПОЛНЕННЫХ РАБОТ", styles['Title']))
    elements.append(Paragraph(f"По договору № {stage['contract_number']}", styles['Normal']))
    elements.append(Paragraph(f"Заказчик: {stage['counterparty_name']}", styles['Normal']))
    elements.append(Paragraph(f"<br/>Этап работ: <b>{stage['stage_name']}</b>", styles['Normal']))
    elements.append(Paragraph(f"Стоимость этапа: {stage['planned_cost']} руб.", styles['Normal']))
    elements.append(Paragraph(f"Статус: {stage['status']}", styles['Normal']))
    elements.append(Paragraph("<br/><br/>Подписи сторон:", styles['Normal']))
    elements.append(Paragraph("Исполнитель: _________________", styles['Normal']))
    elements.append(Paragraph("Заказчик: _________________", styles['Normal']))
    doc.build(elements)
    return FileResponse(temp_file.name, filename=f"Акт_этапа_{stage_id}.pdf", media_type="application/pdf")

@app.post("/import/counterparties/csv")
async def import_counterparties_csv(file: UploadFile = File(...)):
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Файл должен быть в формате CSV")
    content = await file.read()
    text = None
    for encoding in ['utf-8', 'cp1251', 'utf-8-sig']:
        try:
            text = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise HTTPException(status_code=400, detail="Не удалось прочитать файл. Используйте кодировку UTF-8 или Windows-1251")

    csv_reader = csv.DictReader(io.StringIO(text), delimiter=',')
    conn = get_db_connection()
    cur = conn.cursor()
    count = 0
    try:
        for row in csv_reader:
            if 'name' in row and row['name']:
                cur.execute(
                    """INSERT INTO counterparties (name, inn, contact_person, phone, email, address) 
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (row.get('name', ''), row.get('inn', ''), row.get('contact_person', ''), 
                     row.get('phone', ''), row.get('email', ''), row.get('address', ''))
                )
                count += 1
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при импорте: {str(e)}")
    finally:
        cur.close()
        conn.close()
    return {"message": f"Успешно импортировано {count} контрагентов"}