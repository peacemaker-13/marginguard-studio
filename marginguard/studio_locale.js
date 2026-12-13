"use strict";
const MG_STRINGS = {
  "skip": [
    "Перейти к содержимому",
    "Skip to content",
    "Μετάβαση στο περιεχόμενο"
  ],
  "rail": [
    "Рабочее пространство",
    "Workspace",
    "Χώρος εργασίας"
  ],
  "nav": [
    "Навигация",
    "Navigation",
    "Πλοήγηση"
  ],
  "work": [
    "Сверка",
    "Reconciliation",
    "Συμφωνία"
  ],
  "guide": [
    "Инструкция",
    "Guide",
    "Οδηγός"
  ],
  "local": [
    "Локальный режим",
    "Local mode",
    "Τοπική λειτουργία"
  ],
  "pilot": [
    "Локальный пилот",
    "Local pilot",
    "Τοπική πιλοτική έκδοση"
  ],
  "synthetic": [
    "Демо · вымышленные данные",
    "Demo · sample data",
    "Επίδειξη · δοκιμαστικά δεδομένα"
  ],
  "language": [
    "Язык интерфейса",
    "Interface language",
    "Γλώσσα περιβάλλοντος"
  ],
  "kicker": [
    "КОНТРОЛЬ ЗАКУПОК",
    "PURCHASE CONTROL",
    "ΕΛΕΓΧΟΣ ΠΡΟΜΗΘΕΙΩΝ"
  ],
  "hero": [
    "Сверка без догадок.",
    "Reconcile with confidence.",
    "Συμφωνία χωρίς υποθέσεις."
  ],
  "heroText": [
    "Сопоставьте заказ, поставку и счёт. Проверьте расхождения и выгрузите результат в Excel.",
    "Match purchase orders, deliveries and invoices. Review discrepancies and export to Excel.",
    "Αντιστοιχίστε παραγγελίες, παραδόσεις και τιμολόγια. Ελέγξτε τις αποκλίσεις και εξαγάγετε το αποτέλεσμα σε Excel."
  ],
  "access": [
    "Доступ к отчётам",
    "Report access",
    "Πρόσβαση στις αναφορές"
  ],
  "accessHelp": [
    "Введите ключ рабочего пространства из окна запуска.",
    "Enter the workspace key shown in the launch window.",
    "Εισαγάγετε το κλειδί του χώρου εργασίας που εμφανίζεται στο παράθυρο εκκίνησης."
  ],
  "key": [
    "Ключ оператора",
    "Operator key",
    "Κλειδί χειριστή"
  ],
  "connect": [
    "Открыть отчёты",
    "Open reports",
    "Άνοιγμα αναφορών"
  ],
  "leave": [
    "Выйти",
    "Sign out",
    "Αποσύνδεση"
  ],
  "step1": [
    "ШАГ 01",
    "STEP 01",
    "ΒΗΜΑ 01"
  ],
  "intake": [
    "Загрузите документы",
    "Upload documents",
    "Μεταφόρτωση εγγράφων"
  ],
  "intakeText": [
    "Три файла CSV или XLSX, до 2 МиБ каждый.",
    "Three CSV or XLSX files, up to 2 MiB each.",
    "Τρία αρχεία CSV ή XLSX, έως 2 MiB το καθένα."
  ],
  "orders": [
    "Заказ",
    "Purchase order",
    "Παραγγελία"
  ],
  "ordersTip": [
    "Что согласовано с поставщиком",
    "What you agreed with the supplier",
    "Τι συμφωνήθηκε με τον προμηθευτή"
  ],
  "deliveries": [
    "Накладная",
    "Delivery note",
    "Δελτίο αποστολής"
  ],
  "deliveriesTip": [
    "Что фактически поставлено",
    "What was actually delivered",
    "Τι παραδόθηκε στην πράξη"
  ],
  "invoices": [
    "Счёт",
    "Invoice",
    "Τιμολόγιο"
  ],
  "invoicesTip": [
    "Что выставлено к оплате",
    "What the supplier billed",
    "Τι χρέωσε ο προμηθευτής"
  ],
  "choose": [
    "Выбрать файл",
    "Choose file",
    "Επιλογή αρχείου"
  ],
  "mapped": [
    "Бухгалтерская выгрузка",
    "Accounting export",
    "Εξαγωγή λογιστηρίου"
  ],
  "mappedTip": [
    "Включайте только для CSV, сопоставленного с вашей схемой.",
    "Use only for an invoice CSV whose columns have been mapped to your setup.",
    "Χρησιμοποιήστε το μόνο για CSV τιμολογίου με στηλοθεσία που έχει αντιστοιχιστεί."
  ],
  "more": [
    "Подробнее",
    "More information",
    "Περισσότερες πληροφορίες"
  ],
  "manual": [
    "Ввести строки счёта вручную",
    "Enter invoice lines manually",
    "Χειροκίνητη εισαγωγή γραμμών τιμολογίου"
  ],
  "manualText": [
    "Перенесите сверенные с оригиналом строки в CSV.",
    "Enter invoice lines checked against the original as CSV.",
    "Εισαγάγετε σε CSV τις γραμμές που ελέγξατε με βάση το πρωτότυπο."
  ],
  "confirm": [
    "Я сверил эти строки с оригиналом.",
    "I checked these lines against the original.",
    "Έλεγξα αυτές τις γραμμές με βάση το πρωτότυπο."
  ],
  "audit": [
    "Сверить",
    "Reconcile",
    "Εκτέλεση συμφωνίας"
  ],
  "demo": [
    "Тестовая выгрузка",
    "Try sample data",
    "Δοκιμή με δείγμα"
  ],
  "optional": [
    "ДОПОЛНИТЕЛЬНО",
    "OPTIONAL",
    "ΠΡΟΑΙΡΕΤΙΚΟ"
  ],
  "scan": [
    "Распознавание скана",
    "Scan recognition",
    "Αναγνώριση σάρωσης"
  ],
  "scanText": [
    "PDF, PNG или JPEG до 5 МиБ. Для PDF — до трёх страниц.",
    "PDF, PNG or JPEG up to 5 MiB. PDFs can have up to three pages.",
    "PDF, PNG ή JPEG έως 5 MiB. Τα PDF μπορούν να έχουν έως τρεις σελίδες."
  ],
  "source": [
    "Исходный скан",
    "Source scan",
    "Αρχική σάρωση"
  ],
  "ocrLang": [
    "Язык документа",
    "Document language",
    "Γλώσσα εγγράφου"
  ],
  "ocrEn": [
    "Английский",
    "English",
    "Αγγλικά"
  ],
  "ocrMix": [
    "Английский + греческий",
    "English + Greek",
    "Αγγλικά + Ελληνικά"
  ],
  "ocrEl": [
    "Греческий",
    "Greek",
    "Ελληνικά"
  ],
  "ocr": [
    "Распознать скан",
    "Read scan",
    "Ανάγνωση σάρωσης"
  ],
  "ocrCaution": [
    "Результат — черновик. Цифры не попадают в сверку автоматически.",
    "OCR produces a draft. Numbers are never imported automatically.",
    "Η αναγνώριση παράγει προσχέδιο. Τα ποσά δεν εισάγονται αυτόματα."
  ],
  "draft": [
    "Черновик распознавания",
    "Recognition draft",
    "Προσχέδιο αναγνώρισης"
  ],
  "page": [
    "Страница",
    "Page",
    "Σελίδα"
  ],
  "step2": [
    "ШАГ 02",
    "STEP 02",
    "ΒΗΜΑ 02"
  ],
  "results": [
    "Результаты и история",
    "Results and history",
    "Αποτελέσματα και ιστορικό"
  ],
  "auditPicker": [
    "Отчёт",
    "Report",
    "Αναφορά"
  ],
  "read": [
    "Открыть",
    "Open",
    "Άνοιγμα"
  ],
  "empty": [
    "Выберите отчёт или загрузите документы, чтобы увидеть расхождения.",
    "Select a report or upload documents to see discrepancies.",
    "Επιλέξτε αναφορά ή μεταφορτώστε έγγραφα για να δείτε τις αποκλίσεις."
  ],
  "exposure": [
    "Потенциальное расхождение",
    "Potential discrepancy",
    "Πιθανή απόκλιση"
  ],
  "items": [
    "Позиций для проверки",
    "Items to review",
    "Εγγραφές για έλεγχο"
  ],
  "state": [
    "Статус",
    "Status",
    "Κατάσταση"
  ],
  "net": [
    "Без НДС. Это оценка для проверки, не подтверждённая экономия.",
    "Excludes VAT. This estimate is for review, not confirmed savings.",
    "Χωρίς ΦΠΑ. Πρόκειται για εκτίμηση προς έλεγχο, όχι για επιβεβαιωμένη εξοικονόμηση."
  ],
  "xlsx": [
    "Скачать Excel",
    "Download Excel",
    "Λήψη Excel"
  ],
  "reviewed": [
    "Проверено",
    "Reviewed",
    "Ελεγμένο"
  ],
  "follow": [
    "Нужна проверка",
    "Needs follow-up",
    "Χρειάζεται επανέλεγχος"
  ],
  "unreviewed": [
    "Не проверено",
    "Not reviewed",
    "Δεν έχει ελεγχθεί"
  ],
  "remove": [
    "Удалить отчёт",
    "Delete report",
    "Διαγραφή αναφοράς"
  ],
  "guideKicker": [
    "КАК ПОЛЬЗОВАТЬСЯ",
    "QUICK START",
    "ΓΡΗΓΟΡΗ ΕΚΚΙΝΗΣΗ"
  ],
  "guideTitle": [
    "От файлов до отчёта.",
    "From files to report.",
    "Από τα αρχεία στην αναφορά."
  ],
  "guideLead": [
    "Как загрузить документы, проверить цифры и получить понятный отчёт.",
    "Upload documents, verify the numbers and create a clear report.",
    "Μεταφορτώστε έγγραφα, ελέγξτε τα ποσά και δημιουργήστε μια σαφή αναφορά."
  ],
  "g1": [
    "Войдите",
    "Open your workspace",
    "Ανοίξτε τον χώρο εργασίας"
  ],
  "g1t": [
    "Скопируйте ключ из окна запуска. Он открывает только ваше рабочее пространство.",
    "Copy the key from the launch window. It opens only your workspace.",
    "Αντιγράψτε το κλειδί από το παράθυρο εκκίνησης. Ανοίγει μόνο τον δικό σας χώρο εργασίας."
  ],
  "g2": [
    "Загрузите три файла",
    "Upload three files",
    "Μεταφορτώστε τρία αρχεία"
  ],
  "g2t": [
    "Заказ, накладная и счёт. Для бухгалтерского CSV администратор заранее настраивает соответствие колонок.",
    "Upload the purchase order, delivery note and invoice. For an accounting CSV, ask the administrator to map its columns first.",
    "Μεταφορτώστε την παραγγελία, το δελτίο αποστολής και το τιμολόγιο. Για λογιστικό CSV, ο διαχειριστής πρέπει πρώτα να αντιστοιχίσει τις στήλες."
  ],
  "g3": [
    "Сверьте скан вручную",
    "Check the scan manually",
    "Ελέγξτε τη σάρωση χειροκίνητα"
  ],
  "g3t": [
    "OCR необязателен. Сравните распознанные строки с оригиналом и подтвердите ручной ввод.",
    "OCR is optional. Compare the recognized lines with the original and confirm your manual entry.",
    "Η αναγνώριση είναι προαιρετική. Συγκρίνετε τις γραμμές με το πρωτότυπο και επιβεβαιώστε τη χειροκίνητη εισαγωγή."
  ],
  "g4": [
    "Разберите расхождения",
    "Review discrepancies",
    "Ελέγξτε τις αποκλίσεις"
  ],
  "g4t": [
    "Проверьте цену, количество и дубли. Скачайте Excel и сохраните статус. Оплата не запускается.",
    "Check prices, quantities and duplicates. Download Excel and save the review status. No payment is triggered.",
    "Ελέγξτε τιμές, ποσότητες και διπλές εγγραφές. Κατεβάστε το Excel και αποθηκεύστε την κατάσταση ελέγχου. Δεν εκκινείται πληρωμή."
  ],
  "boundaries": [
    "Что важно знать",
    "Important limits",
    "Σημαντικοί περιορισμοί"
  ],
  "b1": [
    "До 2 МиБ на файл CSV или XLSX; в XLSX используется первый лист без формул.",
    "Up to 2 MiB per CSV or XLSX file. Only the first XLSX sheet is read, and formulas are not allowed.",
    "Έως 2 MiB ανά αρχείο CSV ή XLSX. Διαβάζεται μόνο το πρώτο φύλλο του XLSX, χωρίς τύπους."
  ],
  "b2": [
    "Скан обрабатывается локально. Оригиналы не сохраняются в отчётах.",
    "Scans are processed locally. Original files are not retained with reports.",
    "Οι σαρώσεις υποβάλλονται σε τοπική επεξεργασία. Τα πρωτότυπα δεν αποθηκεύονται στις αναφορές."
  ],
  "b3": [
    "Демо рассчитано на вымышленные данные. При закрытии демо его отчёты удаляются.",
    "Use sample data in the demo. Demo reports are deleted on normal shutdown.",
    "Χρησιμοποιήστε δοκιμαστικά δεδομένα στην επίδειξη. Οι αναφορές διαγράφονται κατά τον κανονικό τερματισμό."
  ],
  "b4": [
    "Сохранённая копия Excel остаётся у вас, даже если отчёт удалён в приложении.",
    "A downloaded Excel copy remains on your computer even if you delete the report in the app.",
    "Το αντίγραφο Excel που κατεβάσατε παραμένει στον υπολογιστή, ακόμη κι αν διαγράψετε την αναφορά στην εφαρμογή."
  ],
  "back": [
    "Вернуться к сверке",
    "Back to reconciliation",
    "Επιστροφή στη συμφωνία"
  ],
  "badKey": [
    "Проверьте ключ оператора.",
    "Check the operator key.",
    "Ελέγξτε το κλειδί χειριστή."
  ],
  "forbidden": [
    "Нет доступа.",
    "Access denied.",
    "Δεν επιτρέπεται η πρόσβαση."
  ],
  "missing": [
    "Отчёт не найден.",
    "Report not found.",
    "Δεν βρέθηκε η αναφορά."
  ],
  "large": [
    "Файл слишком большой.",
    "File is too large.",
    "Το αρχείο είναι πολύ μεγάλο."
  ],
  "media": [
    "Неподдерживаемый тип файла.",
    "Unsupported file type.",
    "Μη υποστηριζόμενος τύπος αρχείου."
  ],
  "invalid": [
    "Проверьте формат, обязательные поля и параметры импорта.",
    "Check the format, required fields and import settings.",
    "Ελέγξτε τη μορφή, τα υποχρεωτικά πεδία και τις ρυθμίσεις εισαγωγής."
  ],
  "busy": [
    "Распознавание занято.",
    "Recognition is busy.",
    "Η αναγνώριση είναι απασχολημένη."
  ],
  "offlineOCR": [
    "Локальное распознавание не настроено.",
    "Local recognition is not configured.",
    "Η τοπική αναγνώριση δεν έχει ρυθμιστεί."
  ],
  "fail": [
    "Не удалось выполнить запрос.",
    "Request failed.",
    "Το αίτημα απέτυχε."
  ],
  "working": [
    "Выполняю…",
    "Working…",
    "Σε εξέλιξη…"
  ],
  "openOk": [
    "Рабочее пространство открыто.",
    "Workspace opened.",
    "Ο χώρος εργασίας άνοιξε."
  ],
  "closed": [
    "Ключ и черновик очищены в этой вкладке.",
    "The key and draft were cleared from this tab.",
    "Το κλειδί και το προσχέδιο διαγράφηκαν από αυτή την καρτέλα."
  ],
  "saved": [
    "Сверка завершена.",
    "Reconciliation complete.",
    "Η συμφωνία ολοκληρώθηκε."
  ],
  "repeat": [
    "Эта сверка уже есть, дубликат не создан.",
    "This reconciliation already exists. No duplicate was created.",
    "Η συμφωνία υπάρχει ήδη. Δεν δημιουργήθηκε διπλή εγγραφή."
  ],
  "needFiles": [
    "Выберите три непустых файла до 2 МиБ.",
    "Choose three nonempty files, up to 2 MiB each.",
    "Επιλέξτε τρία μη κενά αρχεία, έως 2 MiB το καθένα."
  ],
  "confirmManual": [
    "Подтвердите ручной ввод и отключите формат бухгалтерской выгрузки.",
    "Confirm the manual entry and turn off accounting export mode.",
    "Επιβεβαιώστε τη χειροκίνητη εισαγωγή και απενεργοποιήστε τη λειτουργία εξαγωγής λογιστηρίου."
  ],
  "noDemo": [
    "Тестовый набор недоступен.",
    "Sample data is unavailable.",
    "Το δείγμα δεν είναι διαθέσιμο."
  ],
  "oneScan": [
    "Выберите один скан до 5 МиБ.",
    "Choose one scan up to 5 MiB.",
    "Επιλέξτε μία σάρωση έως 5 MiB."
  ],
  "scanType": [
    "Нужен PDF, PNG или JPEG.",
    "Choose a PDF, PNG or JPEG.",
    "Επιλέξτε αρχείο PDF, PNG ή JPEG."
  ],
  "ocrOk": [
    "Черновик готов. Сверьте цифры с оригиналом; в аудит ничего не добавлено.",
    "Draft ready. Compare the numbers with the original; nothing was added to the audit.",
    "Το προσχέδιο είναι έτοιμο. Συγκρίνετε τα ποσά με το πρωτότυπο· δεν προστέθηκε εγγραφή."
  ],
  "chooseReport": [
    "Сначала откройте выбранный отчёт.",
    "Open the selected report first.",
    "Ανοίξτε πρώτα την επιλεγμένη αναφορά."
  ],
  "reportOpen": [
    "Отчёт открыт.",
    "Report opened.",
    "Η αναφορά άνοιξε."
  ],
  "stateSaved": [
    "Статус проверки сохранён. Платёж не выполнялся.",
    "Review status saved. No payment was made.",
    "Η κατάσταση ελέγχου αποθηκεύτηκε. Δεν έγινε πληρωμή."
  ],
  "deleteAsk": [
    "Удалить только этот отчёт? ID: ",
    "Delete only this report? ID: ",
    "Να διαγραφεί μόνο αυτή η αναφορά; ID: "
  ],
  "deleted": [
    "Выбранный отчёт удалён.",
    "Selected report deleted.",
    "Η επιλεγμένη αναφορά διαγράφηκε."
  ],
  "chooseSaved": [
    "Выбрать отчёт",
    "Select a report",
    "Επιλογή αναφοράς"
  ],
  "noneIssues": [
    "Расхождений в этом наборе не найдено.",
    "No discrepancies found in this batch.",
    "Δεν βρέθηκαν αποκλίσεις σε αυτό το σύνολο."
  ],
  "metaOrder": [
    "заказ",
    "order",
    "παραγγελία"
  ],
  "metaInvoice": [
    "счёт",
    "invoice",
    "τιμολόγιο"
  ],
  "metaLine": [
    "стр.",
    "line",
    "γραμμή"
  ],
  "genericIssue": [
    "Расхождение",
    "Discrepancy",
    "Απόκλιση"
  ],
  "AMBIGUOUS_ORDER": [
    "Дубль строки заказа",
    "Duplicate order line",
    "Διπλή γραμμή παραγγελίας"
  ],
  "DUPLICATE_DELIVERY": [
    "Дубль накладной",
    "Duplicate delivery reference",
    "Διπλή αναφορά παράδοσης"
  ],
  "UNMATCHED_DELIVERY": [
    "Поставка без совпадающего заказа",
    "Delivery without a matching order",
    "Παράδοση χωρίς αντίστοιχη παραγγελία"
  ],
  "DUPLICATE_INVOICE_LINE": [
    "Дубль строки счёта",
    "Duplicate invoice line",
    "Διπλή γραμμή τιμολογίου"
  ],
  "AMBIGUOUS_REFERENCE": [
    "Неоднозначная связь документов",
    "Ambiguous document reference",
    "Ασαφής συσχέτιση εγγράφων"
  ],
  "UNMATCHED_INVOICE": [
    "Счёт без совпадающего заказа",
    "Invoice without a matching order",
    "Τιμολόγιο χωρίς αντίστοιχη παραγγελία"
  ],
  "QUANTITY_EXCESS": [
    "Лишнее количество",
    "Excess quantity",
    "Υπερβάλλουσα ποσότητα"
  ],
  "PRICE_INCREASE": [
    "Цена выше согласованной",
    "Price above agreement",
    "Τιμή πάνω από τη συμφωνημένη"
  ],
  "detailQty": [
    "В счёте: {0} · подтверждено: {1} · сверх: {2}",
    "Billed: {0} · verified: {1} · excess: {2}",
    "Τιμολογήθηκε: {0} · επαληθεύτηκε: {1} · υπέρβαση: {2}"
  ],
  "detailPrice": [
    "Согласовано: {0} · в счёте: {1} · количество: {2}",
    "Agreed: {0} · billed: {1} · quantity: {2}",
    "Συμφωνήθηκε: {0} · τιμολογήθηκε: {1} · ποσότητα: {2}"
  ],
  "detailDuplicate": [
    "Дубль не включён в сумму.",
    "Duplicate excluded from the total.",
    "Η διπλή εγγραφή εξαιρείται από το σύνολο."
  ],
  "detailManual": [
    "Проверьте ссылки в исходных документах.",
    "Check references against the original documents.",
    "Ελέγξτε τις αναφορές με βάση τα πρωτότυπα έγγραφα."
  ]
,
  "sourceConflict":["Выберите один источник счёта: уберите файл или закройте ручной ввод.","Choose one invoice source: remove the file or close manual entry.","Επιλέξτε μία πηγή τιμολογίου: αφαιρέστε το αρχείο ή κλείστε τη χειροκίνητη εισαγωγή."],
  "reviewSavedRefresh":["Статус сохранён, но обновить отчёт не удалось. Откройте его заново.","Status saved, but the report could not be refreshed. Open it again.","Η κατάσταση αποθηκεύτηκε, αλλά η αναφορά δεν ανανεώθηκε. Ανοίξτε την ξανά."],
  "accessActive":["Доступ открыт","Workspace access active","Η πρόσβαση είναι ενεργή"],
  "accessActiveHelp":["Ключ хранится только до выхода или перезагрузки вкладки.","The key is cleared when you sign out or reload this tab.","Το κλειδί διαγράφεται όταν αποσυνδεθείτε ή ανανεώσετε την καρτέλα."]
};
