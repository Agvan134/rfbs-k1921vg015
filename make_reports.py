from pathlib import Path
from xml.sax.saxutils import escape
import json, csv, os, shutil
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak,Preformatted,Image,Table,TableStyle
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.graphics.shapes import Drawing,Rect,Line,String
import subprocess
root=Path(__file__).resolve().parent
out=root/'reports';out.mkdir(exist_ok=True)
fontdir=Path(os.environ.get('RFBS_FONT_DIR','C:/Windows/Fonts' if os.name=='nt' else '/usr/share/fonts/truetype/dejavu'))
fontnames=('arial.ttf','arialbd.ttf','consola.ttf') if (fontdir/'arial.ttf').exists() else ('DejaVuSans.ttf','DejaVuSans-Bold.ttf','DejaVuSansMono.ttf')
for family,filename in zip(('Arial','ArialB','Mono'),fontnames):
    pdfmetrics.registerFont(TTFont(family,str(fontdir/filename)))
styles=getSampleStyleSheet()
for k in ('Normal','Heading1','Heading2','Title'):styles[k].fontName='Arial'
styles['Normal'].fontSize=10;styles['Normal'].leading=15;styles['Normal'].spaceAfter=8
styles['Heading1'].fontName='ArialB';styles['Heading1'].fontSize=15;styles['Heading1'].leading=20
styles['Title'].fontSize=21;styles['Title'].leading=27
styles.add(ParagraphStyle(name='CodeSmall',fontName='Mono',fontSize=6.3,leading=8))
metrics=json.loads((root/'checks/metrics.json').read_text())
rows=list(csv.DictReader((root/'checks/tilt_synthetic.csv').open()))
c=canvas.Canvas(str(out/'tilt_plot.pdf'),pagesize=(600,250))
c.setFont('Arial',10)
c.drawString(40,235,'Synthetic angle 45 degrees; EMA alpha=0.1')
for val in (40,42,44,46,48,50):
    y=30+(val-40)*18;c.setStrokeColor(colors.lightgrey);c.line(40,y,580,y)
    c.setFillColor(colors.black);c.drawString(16,y-3,str(val))
for val in range(11):c.drawString(38+val*54,14,str(val))
c.drawString(270,0,'Time, seconds')
for key,color in [('raw_deg',colors.lightblue),('filtered_deg',colors.darkblue)]:
    c.setStrokeColor(color);c.setLineWidth(.7);path=c.beginPath()
    for i,r in enumerate(rows):
        x=40+float(r['time_s'])*54;y=30+(float(r[key])-40)*18
        if i==0:path.moveTo(x,y)
        else:path.lineTo(x,y)
    c.drawPath(path)
c.setFillColor(colors.darkblue);c.drawString(360,235,'Dark: EMA   Light: raw')
c.save()
poppler=os.environ.get('PDFTOPPM') or shutil.which('pdftoppm')
if not poppler:
    fallback=Path('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt/dependencies/native/poppler/Library/bin/pdftoppm.exe')
    if fallback.exists():poppler=str(fallback)
    else:raise SystemExit('Install Poppler or set PDFTOPPM to pdftoppm executable')
subprocess.run([poppler,'-png','-singlefile','-scale-to','1200',str(out/'tilt_plot.pdf'),str(out/'tilt')],check=True)
def p(text):return Paragraph(escape(text).replace('\n','<br/>'),styles['Normal'])
def heading(text):return Paragraph(escape(text),styles['Heading1'])
def wiring(kind):
    d=Drawing(500,200)
    def text(x,y,t,size=9):d.add(String(x,y,t,fontName='Arial',fontSize=size))
    def box(x,y,w,h,label):
        d.add(Rect(x,y,w,h,strokeColor=colors.HexColor('#344054'),fillColor=colors.HexColor('#f2f4f7')))
        text(x+7,y+h-18,label)
    def wire(x1,y1,x2,y2):d.add(Line(x1,y1,x2,y2,strokeWidth=1))
    box(5,45,120,135,'К1921ВГ015')
    if kind=='lab2':
        for y,pin,led in [(135,'PA0','LED1'),(85,'PA1','LED2')]:
            text(80,y+5,pin);wire(125,y,190,y)
            box(190,y-10,60,20,'1 кОм');wire(250,y,310,y)
            box(310,y-15,90,30,led+' A → K');wire(400,y,460,y)
            text(437,y-15,'GND')
        text(5,18,'Внешние светодиоды. Активный уровень 1; нумерация выводов предварительная.')
    else:
        box(190,90,115,80,'Согласование')
        text(197,130,'уровней 3,3/5 В')
        text(197,112,'2 × BSS138')
        box(365,90,125,80,'TM1637, +5 В')
        for y,pin,label in [(145,'PA2','CLK'),(110,'PA3','DIO')]:
            text(85,y+4,pin);wire(125,y,190,y);wire(305,y,365,y);text(330,y+5,label)
        text(177,77,'Подтяжки каждой стороны к своему питанию (4,7 кОм).',8)
        if kind=='course':
            box(215,5,180,45,'MPU-9250, +3,3 В')
            text(220,15,'AD0=GND; nCS=+3,3 В',8)
            text(78,65,'PA4/PA5');wire(125,65,165,65);wire(165,65,165,30);wire(165,30,215,30)
            text(130,10,'SDA/SCL',8)
            text(5,190,'Структурная схема соединений; SDA/SCL подтянуты к +3,3 В.',9)
        else:text(5,18,'Для медленного просмотра: схема ЛР2, PA0/PA1 вместо PA2/PA3.')
        text(5,0 if kind!='course' else 56,'Земля всех устройств общая. Конкретные модули не проверялись.',8)
    return d
def footer(c,d):
    c.setFont('Arial',8);c.setFillColor(colors.HexColor('#667085'))
    c.drawString(40,25,'РФБС • Агеев И. А. • программная проверка, без оборудования')
    c.drawRightString(555,25,str(d.page))
def appendix(story,files):
    story.extend([PageBreak(),heading('Приложение. Исходный код')])
    for f in files:
        story.append(Paragraph(escape(f),styles['Heading2']))
        # Wrap long lines visibly without losing source text; original files remain authoritative.
        text=(root/f).read_text(encoding='utf-8-sig')
        lines=[]
        for line in text.splitlines():
            while len(line)>105:lines.append(line[:105]);line='    '+line[105:]
            lines.append(line)
        story.append(Preformatted('\n'.join(lines),styles['CodeSmall']))
def dialogue(story):
    story.extend([PageBreak(),heading('Приложение. Журнал запросов и ответов')])
    text=(root/'docs/ai_dialogue.txt').read_text(encoding='utf-8')
    for part in text.split('\n\n'):
        if part.strip():story.append(p(part))
def common(story):
    story.extend([heading('Воспроизводимость и ограничения'),p('Сборка: python build.py. Проверка математической модели и протокола: python verify_models.py. Готовые ELF/BIN находятся в build, CSV и журнал проверок — в checks. Для сборки нужен установленный Syntacore GCC; путь можно задать переменной RISCV_BIN.'),p('Аппаратные испытания не проводились: микроконтроллера, датчика и индикатора нет. Python-модель не исполняет ELF и не моделирует регистры периферии. Электрические уровни, длительности на выводах, загрузка прошивки и поведение реального оборудования не подтверждены.'),p('Публичный репозиторий: https://github.com/Agvan134/rfbs-k1921vg015. Настоящий документ — программная версия, не подтверждение выполнения аппаратной части.')])
def ai(story):
    story.append(PageBreak())
    story.extend([heading('Использование ИИ'),p('Работа подготовлена с помощью OpenAI Codex. В текущем этапе использована модель GPT-6 Astra; на предыдущих этапах модель менялась. Тариф: ChatGPT Plus, указан пользователем. В приложении к ЛР2/ЛР3 приведён журнал видимых пользовательских запросов и ответов на момент подготовки; технические вызовы инструментов не включены. Ниже — краткая характеристика использования ИИ.'),p('Запросы пользователя: «Железок у меня нету и не будет ... придется работать без них»; «Хорошо, начинаем». Уточнение варианта: «Агеев». Word-файл исключён по указанию пользователя.'),p('Результат ответа ИИ: исходные тексты программ в приложении, сборочные файлы, генератор сигналов, модель проверки, таблицы CSV и этот черновик. Все заявленные результаты ограничены выполненными программными проверками.'),p('Согласно Terms of Use OpenAI, во взаимоотношениях пользователя и OpenAI права на Output передаются пользователю в пределах применимого права. Это не гарантирует уникальность результата и не отменяет прав на сторонний SDK. Результаты необходимо проверять; запрещено выдавать ИИ-результат за полностью человеческий. В личном тарифе Plus материалы могут использоваться для улучшения моделей в зависимости от настроек; новые диалоги можно исключить из обучения. Фактическая настройка аккаунта не проверялась. Официальные страницы: https://openai.com/policies/terms-of-use/ и https://openai.com/policies/privacy-policy/. Источники проверены 27.11.2026; дополнительно: https://help.openai.com/en/articles/5722486-how-your-data-is-used-to-improve-model-performance.')])
def title(name):
    return [p('Воронежский государственный технический университет\nГруппа бМРТ-241'),Spacer(1,35),Paragraph(name,styles['Title']),Spacer(1,20),p('Дисциплина: «Расширение функциональности беспилотных систем»\nВыполнил: Агеев Иван Андреевич\nСтатус: программная версия для согласования\nВоронеж, 2026'),PageBreak()]
def save(name,story):
    SimpleDocTemplate(str(out/name),rightMargin=40,leftMargin=40,topMargin=40,bottomMargin=45).build(story,onFirstPage=footer,onLaterPages=footer)
s=title('Лабораторная работа №1')
s += [heading('Задание'),p('Установить среду Syntacore и зарегистрировать публичный репозиторий. Передать ссылку преподавателю через сообщения группы.'),heading('Выполненная часть'),p('На компьютере доступна среда E:/учёба/tools/sc-dt. Её компилятором собраны новые лабораторные №2, №3 и курсовой проект. Это подтверждает работоспособность инструментов компиляции и компоновки для выбранных настроек.'),heading('Оставшаяся часть'),p('Публичный репозиторий создан: https://github.com/Agvan134/rfbs-k1921vg015. Сообщение преподавателю не отправлялось. Передача сообщения требует отдельного указания пользователя.')]
common(s);save('lab1.pdf',s)
s=title('Лабораторная работа №2')
s += [heading('Постановка задачи'),p('Два светодиода синхронно отображают биты двух массивов, начиная со старшего бита первого байта. Выводы и период заданы через #define.'),heading('Принятые параметры'),p('Первый массив: 81 42 24 18 (hex); второй: 7E BD DB E7. Период одного бита 250 мс. Полный цикл 32 бита, 8 секунд; после последнего бита последовательность повторяется. Это демонстрационные данные: конкретные массивы в PDF не заданы.'),heading('Предлагаемая схема'),p('PA0 → резистор 1 кОм → анод LED1; катод LED1 → GND.\nPA1 → резистор 1 кОм → анод LED2; катод LED2 → GND.\nВключение — логическая 1. Выводы предварительные, разводка конкретной платы не проверялась.'),heading('Алгоритм и проверки'),p('sequence_next извлекает биты с индексом 7…0, после восьмого бита переходит к следующему байту. Запись DATAOUT обновляет оба выхода одной операцией; таймер mtime задаёт абсолютные сроки переключения. Проверены переход между байтами и три повторения последовательности при запуске C-модуля на Windows: код возврата 0. Модель формирует checks/lab2_states.csv. Прошивка успешно скомпонована в build/lab2.elf и build/lab2.bin.')]
s.extend([heading('Структурная схема соединений'),wiring('lab2')]);common(s);ai(s);appendix(s,['src/sequence.h','src/lab2_main.c','src/sequence_host_check.c']);dialogue(s);save('lab2.pdf',s)
s=title('Лабораторная работа №3')
s += [heading('Постановка задачи'),p('Использовать код ЛР2 для воспроизведения двух последовательностей CLK/DIO, сначала на светодиодах, затем на TM1637 после изменения выводов и периода.'),heading('Реализация'),p('Для демонстрации выбран набор «1234». Генератор создаёт 208 состояний, упакованных в два массива по 26 байт. Общий модуль извлекает состояния MSB-first; байты протокола TM1637 передаются LSB-first. Кадры: 40; C0 06 5B 4F 66; 8A. Между кадрами сформированы START/STOP, после каждого байта отведён девятый такт ACK.'),p('Режим LED_PREVIEW=1: PA0/PA1, период 250 мс. Режим индикатора: PA2=CLK, PA3=DIO, период состояния 10 мкс плюс накладные расходы кода. Логическая 1 на шине означает освобождение линии; это исключает конфликт выхода микроконтроллера с ACK индикатора.'),heading('Предлагаемое соединение'),p('PA2 → CLK, PA3 ↔ DIO, общий GND. Для линий нужны подтяжки к согласованному питанию логики. Питание конкретного модуля и совместимость уровней следует проверить по его документации; подключение модуля с подтяжками к 5 В непосредственно к выводам 3,3 В здесь не предполагается.'),heading('Проверки'),p('Независимый декодер Python восстановил все три ожидаемых кадра из упакованных массивов. Проверено освобождение DIO во всех семи слотах ACK. Проверка не утверждает, что физический индикатор ответил: реальных ACK не было. В прошивке ошибки ACK считаются в tm_ack_errors. Собраны lab3.elf и lab3_preview.elf.'),p('Источник протокола: Titan Micro Electronics, TM1637 V2.4, раздел Interface interpretation: https://cdn.velleman.eu/downloads/29/infosheets/tm1637_datasheet.pdf')]
s.extend([heading('Структурная схема соединений'),wiring('lab3')]);common(s);ai(s);appendix(s,['src/lab3_main.c','src/tm_wave.h','generate_tm1637.py']);dialogue(s);save('lab3.pdf',s)
s=title('Курсовой проект\nВариант №1')
s += [heading('Задание и структура'),p('MPU-9250 → измерение ускорения → экспоненциальное бегущее среднее → угол между измеренным вектором и вертикалью → TM1637. Целевая платформа: К1921ВГ015. Вариант соответствует строке Агеев Иван Андреевич.'),heading('Метод расчёта'),p('Каждая ось фильтруется отдельно: s[k] = s[k−1] + α(x[k] − s[k−1]). Начальное состояние равно первому корректному измерению. Принято α=0,1 при расчётной частоте опроса 100 Гц. Эквивалентная постоянная времени −0,01/ln(0,9) ≈ 0,095 с. Это компромисс между сглаживанием и задержкой, а не оптимизация по реальным измерениям.'),p('θ = acos(sz / sqrt(sx² + sy² + sz²)) · 180/π. Опорная вертикаль принята вдоль +Z в исходном положении; ориентацию датчика нужно учитывать при установке. Значение аргумента ограничивается диапазоном [−1;1]. При норме менее 0,05 g или некорректном числе измерение отвергается. Без калибровки и при поступательном ускорении такая оценка наклона может быть неточной.'),heading('Программная архитектура'),p('course_main.c содержит программный I²C, проверку WHO_AM_I, настройку MPU-9250, чтение шести байт ускорения, перевод в g, вызов tilt_update и вывод целого угла 0…180°. Отсутствие датчика приводит к «----» и повторной инициализации через секунду. Ошибки датчика и дисплея доступны в счётчиках. Вывод обновляется приблизительно десять раз в секунду.'),heading('Предлагаемая распиновка'),p('PA4 ↔ SDA MPU-9250; PA5 → SCL; AD0 → GND (адрес 0x68).\nPA2 → CLK TM1637; PA3 ↔ DIO TM1637.\nОбщая земля. Подтяжки SDA/SCL к 3,3 В; согласование питания и уровней дисплея зависит от конкретного модуля. Номера выводов предварительные.'),heading('Результаты программной модели'),p('Проверены статические углы 0, 30, 45, 60, 90, 120 и 180°, нулевой и NaN-вектор. Для 1000 синтетических отсчётов при истинном угле 45° добавлен независимый гауссов шум σ=0,02 g на каждую ось, seed=241. Первые 100 отсчётов исключены из расчёта ошибки.'),p(f'RMSE без фильтра: {metrics["raw_rmse_deg"]:.4f}°; после фильтра: {metrics["filtered_rmse_deg"]:.4f}°. Результат относится только к выбранному синтетическому сценарию. Прошивка course.elf скомпонована. Дополнительно выполнены 36 проверок C-модулей, включая фильтр и регистровый драйвер с имитацией транспорта. Тесты запускают тот же C-код на Windows x64; sqrtf/acosf вызывают математическую библиотеку Python. GPIO и таймеры не эмулируются. Отдельный тестовый ELF успешно выполнен в QEMU virt для RV32IMFC с newlib sqrtf/acosf; код выхода 0. Это запуск алгоритмов на RISC-V, а не модели периферии К1921ВГ015.'),Image(str(out/'tilt.png'),width=500,height=206),heading('Источники'),p('Задание: исходный PDF вариантов курсового. SDK НИИЭТ: локальная копия platform/Device/K1921VG015. Документация MPU-9250: https://product.tdk.com/en/search/sensor/mortion-inertial/imu/info?part_no=MPU-9250. Карта регистров RM-MPU-9250A-00 rev 1.4 найдена и использована для сверки: https://cdn.sparkfun.com/assets/learn_tutorials/5/5/0/MPU-9250-Register-Map.pdf. Протокол TM1637: https://cdn.velleman.eu/downloads/29/infosheets/tm1637_datasheet.pdf')]
s.extend([heading('Структурная схема соединений'),wiring('course')]);common(s);ai(s);appendix(s,['src/tilt.h','src/mpu9250.h','src/course_main.c']);save('course.pdf',s)
print('Created four draft PDFs in',out)
