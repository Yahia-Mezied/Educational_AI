import os
import csv
import glob
import re
from langchain_community.document_loaders import PyPDFDirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from core.config_loader import get_rag_config


class RAGEngine:
    def __init__(self, auto_ingest=True):
        rag_cfg = get_rag_config()

        # مسارات المجلدات من الـ config
        self.base_docs_dir = rag_cfg["docs_dir"]
        self.base_db_dir = rag_cfg["db_dir"]
        self.supported_formats = rag_cfg.get("supported_formats", [".pdf"])
        self.chunk_size = rag_cfg.get("chunk_size", 500)
        self.chunk_overlap = rag_cfg.get("chunk_overlap", 50)
        self.search_k = rag_cfg.get("search_results_k", 3)
        self.max_file_size_mb = rag_cfg.get("max_file_size_mb", 10)
        self.youtube_enabled = rag_cfg.get("youtube_enabled", True)

        # مسارات الملفات العامة (Global)
        self.global_docs_dir = os.path.join(self.base_docs_dir, "global")
        self.global_db_dir = os.path.join(self.base_db_dir, "global")

        # التأكد من وجود المجلدات
        os.makedirs(self.global_docs_dir, exist_ok=True)
        os.makedirs(self.global_db_dir, exist_ok=True)

        # نموذج الـ Embeddings
        embedding_model = rag_cfg.get(
            "embedding_model",
            "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )
        self.embeddings = HuggingFaceEmbeddings(model_name=embedding_model)

        # التحقق التلقائي من الحاجة لتحميل الملفات العامة
        if auto_ingest:
            needs_ingest = self._check_needs_ingest(self.global_docs_dir, self.global_db_dir)
            if needs_ingest:
                self.ingest_documents(self.global_docs_dir, self.global_db_dir)

        # إعداد الـ Global ChromaDB
        self.global_store = Chroma(
            persist_directory=self.global_db_dir,
            embedding_function=self.embeddings
        )

    # ───────────────────────────────────────────────
    # Per-User Directory Helpers
    # ───────────────────────────────────────────────

    def _get_user_folder_name(self, user_id):
        """إرجاع اسم مجلد آمن باستخدام اسم الطالب ورقمه الأكاديمي"""
        try:
            import sqlite3
            import re
            from core.config_loader import get_database_path
            db_path = get_database_path()
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT name, academic_id FROM users WHERE id = ?", (user_id,))
            user = cursor.fetchone()
            conn.close()
            if user:
                name = user['name'].strip().replace(" ", "_")
                academic_id = user['academic_id'].strip()
                # السماح بالحروف العربية والإنجليزية والأرقام
                safe_name = re.sub(r'[^\w\s\-_ا-ي]', '', name)
                safe_academic_id = re.sub(r'[^\w\s\-_]', '', academic_id)
                if safe_name and safe_academic_id:
                    return f"{safe_name}_{safe_academic_id}"
        except Exception as e:
            print(f"⚠️ Error fetching user name for folder: {e}")
        
        return f"user_{user_id}"

    def _get_user_docs_dir(self, user_id):
        """الحصول على مسار مجلد المستندات الخاص بالطالب"""
        folder_name = self._get_user_folder_name(user_id)
        user_dir = os.path.join(self.base_docs_dir, folder_name)
        os.makedirs(user_dir, exist_ok=True)
        return user_dir

    def _get_user_db_dir(self, user_id):
        """الحصول على مسار مجلد قاعدة البيانات الخاص بالطالب"""
        folder_name = self._get_user_folder_name(user_id)
        user_db = os.path.join(self.base_db_dir, folder_name)
        os.makedirs(user_db, exist_ok=True)
        return user_db

    def _get_user_store(self, user_id):
        """الحصول على ChromaDB store خاص بالطالب (يُنشئ إذا لم يكن موجوداً)"""
        db_dir = self._get_user_db_dir(user_id)
        return Chroma(
            persist_directory=db_dir,
            embedding_function=self.embeddings
        )

    # ───────────────────────────────────────────────
    # Ingestion Check
    # ───────────────────────────────────────────────

    def _check_needs_ingest(self, docs_dir, db_dir):
        """التحقق مما إذا كانت هناك حاجة لتحميل المستندات"""
        try:
            all_files = []
            for fmt in self.supported_formats:
                all_files.extend(glob.glob(os.path.join(docs_dir, f"*{fmt}")))

            if not all_files:
                print(f"⚠️ لا توجد ملفات بالتنسيقات المدعومة في: {docs_dir}")
                return False

            try:
                test_store = Chroma(
                    persist_directory=db_dir,
                    embedding_function=self.embeddings
                )
                count = len(test_store.get()['ids'])
                if count > 0:
                    print(f"✅ قاعدة البيانات تحتوي على {count} قطعة بالفعل ({db_dir}).")
                    return False
            except Exception:
                pass

            print(f"🔍 قاعدة البيانات فارغة ({db_dir})، جاري تحميل المستندات تلقائياً...")
            return True

        except Exception as e:
            print(f"⚠️ خطأ في التحقق التلقائي: {e}")
            return False

    # ───────────────────────────────────────────────
    # Document Loaders
    # ───────────────────────────────────────────────

    def _load_pdf_files(self, docs_dir):
        """تحميل ملفات PDF"""
        documents = []
        try:
            pdf_loader = PyPDFDirectoryLoader(docs_dir)
            pdf_docs = pdf_loader.load()
            if pdf_docs:
                print(f"  📄 PDF: تم تحميل {len(pdf_docs)} صفحة")
                documents.extend(pdf_docs)
        except Exception as e:
            print(f"  ⚠️ خطأ في تحميل PDF: {e}")
        return documents

    def _load_txt_files(self, docs_dir):
        """تحميل ملفات TXT"""
        documents = []
        txt_files = glob.glob(os.path.join(docs_dir, "*.txt"))
        for txt_file in txt_files:
            try:
                loader = TextLoader(txt_file, encoding="utf-8")
                txt_docs = loader.load()
                documents.extend(txt_docs)
            except Exception as e:
                print(f"  ⚠️ خطأ في تحميل {txt_file}: {e}")
        if txt_files:
            print(f"  📝 TXT: تم تحميل {len(txt_files)} ملف")
        return documents

    def _load_docx_files(self, docs_dir):
        """تحميل ملفات DOCX"""
        documents = []
        docx_files = glob.glob(os.path.join(docs_dir, "*.docx"))
        for docx_file in docx_files:
            try:
                from langchain_community.document_loaders import Docx2txtLoader
                loader = Docx2txtLoader(docx_file)
                docx_docs = loader.load()
                documents.extend(docx_docs)
            except ImportError:
                print("  ⚠️ لتحميل ملفات DOCX، ثبّت: pip install docx2txt")
                break
            except Exception as e:
                print(f"  ⚠️ خطأ في تحميل {docx_file}: {e}")
        if docx_files:
            print(f"  📋 DOCX: تم تحميل {len(docx_files)} ملف")
        return documents

    def _load_pptx_files(self, docs_dir):
        """تحميل ملفات PowerPoint (PPTX)"""
        documents = []
        pptx_files = glob.glob(os.path.join(docs_dir, "*.pptx"))
        for pptx_file in pptx_files:
            try:
                from pptx import Presentation
                prs = Presentation(pptx_file)
                slide_texts = []
                for slide_num, slide in enumerate(prs.slides, 1):
                    slide_content = []
                    for shape in slide.shapes:
                        if shape.has_text_frame:
                            for paragraph in shape.text_frame.paragraphs:
                                text = paragraph.text.strip()
                                if text:
                                    slide_content.append(text)
                    if slide_content:
                        slide_texts.append(f"[Slide {slide_num}]\n" + "\n".join(slide_content))
                
                if slide_texts:
                    full_text = "\n\n".join(slide_texts)
                    doc = Document(
                        page_content=full_text,
                        metadata={"source": pptx_file, "type": "pptx"}
                    )
                    documents.append(doc)
            except ImportError:
                print("  ⚠️ لتحميل ملفات PPTX، ثبّت: pip install python-pptx")
                break
            except Exception as e:
                print(f"  ⚠️ خطأ في تحميل {pptx_file}: {e}")
        if pptx_files:
            print(f"  📊 PPTX: تم تحميل {len(pptx_files)} ملف")
        return documents

    def _load_csv_files(self, docs_dir):
        """تحميل ملفات CSV"""
        documents = []
        csv_files = glob.glob(os.path.join(docs_dir, "*.csv"))
        for csv_file in csv_files:
            try:
                with open(csv_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    rows = []
                    for row in reader:
                        row_text = " | ".join([f"{k}: {v}" for k, v in row.items() if v])
                        rows.append(row_text)
                
                if rows:
                    # نقسم الصفوف إلى مجموعات لتجنب قطع كبيرة جداً
                    batch_size = 20
                    for i in range(0, len(rows), batch_size):
                        batch = rows[i:i + batch_size]
                        batch_text = "\n".join(batch)
                        doc = Document(
                            page_content=batch_text,
                            metadata={"source": csv_file, "type": "csv", "batch": i // batch_size}
                        )
                        documents.append(doc)
            except Exception as e:
                print(f"  ⚠️ خطأ في تحميل {csv_file}: {e}")
        if csv_files:
            print(f"  📈 CSV: تم تحميل {len(csv_files)} ملف")
        return documents

    def _load_documents(self, docs_dir):
        """تحميل جميع المستندات حسب التنسيقات المدعومة"""
        all_documents = []

        if ".pdf" in self.supported_formats:
            all_documents.extend(self._load_pdf_files(docs_dir))

        if ".txt" in self.supported_formats:
            all_documents.extend(self._load_txt_files(docs_dir))

        if ".docx" in self.supported_formats:
            all_documents.extend(self._load_docx_files(docs_dir))

        if ".pptx" in self.supported_formats:
            all_documents.extend(self._load_pptx_files(docs_dir))

        if ".csv" in self.supported_formats:
            all_documents.extend(self._load_csv_files(docs_dir))

        return all_documents



    # ───────────────────────────────────────────────
    # Ingestion Methods
    # ───────────────────────────────────────────────

    def ingest_documents(self, docs_dir=None, db_dir=None):
        """قراءة الملفات، تقطيعها، وتخزينها في قاعدة البيانات"""
        if docs_dir is None:
            docs_dir = self.global_docs_dir
        if db_dir is None:
            db_dir = self.global_db_dir

        print(f"جاري فحص مجلد المستندات: {docs_dir}")
        documents = self._load_documents(docs_dir)

        if not documents:
            print(f"⚠️ لم يتم العثور على ملفات في مجلد {docs_dir}.")
            return False

        print(f"تم العثور على {len(documents)} مستند. جاري التقطيع...")

        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=["\n\n", "\n", ".", " ", ""]
        )

        chunks = text_splitter.split_documents(documents)
        print(f"تم تقسيم المستندات إلى {len(chunks)} قطعة.")

        store = Chroma.from_documents(
            documents=chunks,
            embedding=self.embeddings,
            persist_directory=db_dir
        )

        # تحديث الـ global store إذا كان هو المستهدف
        if db_dir == self.global_db_dir:
            self.global_store = store

        print(f"✅ تم الحفظ بنجاح! ({db_dir})")
        return True

    def ingest_user_documents(self, user_id):
        """تحميل ملفات طالب محدد وتخزينها في مساحته الخاصة"""
        docs_dir = self._get_user_docs_dir(user_id)
        db_dir = self._get_user_db_dir(user_id)
        return self.ingest_documents(docs_dir, db_dir)

    # ───────────────────────────────────────────────
    # Search (Global + User)
    # ───────────────────────────────────────────────

    def search(self, query, k=None, user_id=None):
        """البحث في الملفات العامة + ملفات الطالب الخاصة (إن وجدت)"""
        search_k = k if k is not None else self.search_k
        results = []

        # 1) البحث في الملفات العامة
        try:
            global_results = self.global_store.similarity_search(query, k=search_k)
            results.extend([doc.page_content for doc in global_results])
        except Exception as e:
            print(f"⚠️ Global search error: {e}")

        # 2) البحث في ملفات الطالب الخاصة (إن وجدت)
        if user_id is not None:
            user_db_dir = self._get_user_db_dir(user_id)
            try:
                user_store = Chroma(
                    persist_directory=user_db_dir,
                    embedding_function=self.embeddings
                )
                # التأكد من وجود بيانات
                if len(user_store.get()['ids']) > 0:
                    user_results = user_store.similarity_search(query, k=search_k)
                    results.extend([doc.page_content for doc in user_results])
            except Exception as e:
                print(f"⚠️ User_{user_id} search error: {e}")

        # إزالة المكرر والحفاظ على الترتيب
        seen = set()
        unique_results = []
        for r in results:
            if r not in seen:
                seen.add(r)
                unique_results.append(r)

        return unique_results[:search_k * 2]  # نرجع ضعف العدد المطلوب (عام + خاص)

    # ───────────────────────────────────────────────
    # File Validation
    # ───────────────────────────────────────────────

    def validate_file(self, filename, file_size_bytes):
        """التحقق من نوع وحجم الملف قبل الرفع"""
        ext = os.path.splitext(filename)[1].lower()
        if ext not in self.supported_formats:
            return False, f"Unsupported file type '{ext}'. Allowed: {', '.join(self.supported_formats)}"

        max_bytes = self.max_file_size_mb * 1024 * 1024
        if file_size_bytes > max_bytes:
            return False, f"File too large. Maximum size is {self.max_file_size_mb}MB."

        return True, "OK"

    # ───────────────────────────────────────────────
    # User File Management
    # ───────────────────────────────────────────────

    def get_user_sources(self, user_id):
        """إرجاع قائمة بجميع مصادر الطالب (ملفات + يوتيوب) من قاعدة البيانات الخاصة به"""
        user_db_dir = self._get_user_db_dir(user_id)
        sources = set()
        try:
            user_store = Chroma(
                persist_directory=user_db_dir,
                embedding_function=self.embeddings
            )
            data = user_store.get()
            if data and 'metadatas' in data:
                for meta in data['metadatas']:
                    if meta and 'source' in meta:
                        sources.add(meta['source'])
        except Exception as e:
            print(f"⚠️ Error fetching user sources: {e}")
        
        return list(sources)

    def delete_user_source(self, user_id, source_name):
        """حذف مصدر محدد للطالب من قاعدة البيانات (ومن السيرفر إن كان ملفاً)"""
        user_db_dir = self._get_user_db_dir(user_id)
        deleted_from_db = False
        
        # 1. الحذف من Chroma DB
        try:
            user_store = Chroma(
                persist_directory=user_db_dir,
                embedding_function=self.embeddings
            )
            
            # في الإصدارات الأحدث لـ Chroma، يتم الحذف هكذا
            collection = user_store._collection
            collection.delete(where={"source": source_name})
            deleted_from_db = True
            print(f"✅ تم حذف {source_name} من قاعدة البيانات لـ user_{user_id}")
        except Exception as e:
            print(f"⚠️ Error deleting source from vector db: {e}")
            return False, f"فشل الحذف من قاعدة البيانات: {str(e)}"
            
        # 2. الحذف الفعلي من السيرفر (إذا لم يكن يوتيوب)
        if not source_name.startswith("youtube:"):
            try:
                if os.path.exists(source_name):
                    os.remove(source_name)
                    print(f"✅ تم حذف الملف {source_name} من السيرفر")
            except Exception as e:
                print(f"⚠️ Error deleting file from disk: {e}")
                # لا نرجع خطأ هنا لأن الأهم هو الحذف من DB
                
        return True, "تم الحذف بنجاح"