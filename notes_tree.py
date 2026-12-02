#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
برنامج تنظيم النصوص والملاحظات بنظام هرمي (شجري)
==================================================
يتيح إنشاء عناوين رئيسية وتفريعها إلى مستويات غير محدودة
(سنة -> شهر -> أسبوع -> يوم ... أو أي تسمية يختارها المستخدم)،
وإضافة فقرات / نقاط تحت أي عنوان، مع عرض شجري وحفظ/استرجاع من ملف JSON.
"""

import json
import os
import sys
from datetime import datetime

DATA_FILE = "notes_data.json"


class Node:
    """
    يمثل عقدة واحدة في الشجرة.
    يمكن أن تكون "عنوان" (heading) أو "محتوى" (content: فقرة أو نقطة).
    """
    _next_id = 1  # عداد تلقائي لتوليد معرف فريد لكل عقدة

    def __init__(self, title, node_type="heading", content_type=None, node_id=None):
        if node_id is None:
            self.id = Node._next_id
            Node._next_id += 1
        else:
            self.id = node_id
        self.title = title                  # نص العنوان أو الفقرة/النقطة
        self.node_type = node_type          # "heading" أو "content"
        self.content_type = content_type    # "paragraph" أو "bullet" (فقط لو node_type = content)
        self.children = []                  # قائمة العقد الفرعية (Node objects)
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    def add_child(self, node):
        self.children.append(node)

    def to_dict(self):
        """تحويل العقدة وكل أبنائها إلى قاموس (dict) قابل للحفظ في JSON."""
        return {
            "id": self.id,
            "title": self.title,
            "node_type": self.node_type,
            "content_type": self.content_type,
            "created_at": self.created_at,
            "children": [child.to_dict() for child in self.children],
        }

    @staticmethod
    def from_dict(data):
        """إعادة بناء عقدة (وكل أبنائها) من قاموس تم تحميله من JSON."""
        node = Node(
            title=data["title"],
            node_type=data.get("node_type", "heading"),
            content_type=data.get("content_type"),
            node_id=data["id"],
        )
        node.created_at = data.get("created_at", node.created_at)
        for child_data in data.get("children", []):
            node.add_child(Node.from_dict(child_data))
        # تحديث العداد العام حتى لا تتكرر المعرفات لاحقاً
        if node.id >= Node._next_id:
            Node._next_id = node.id + 1
        return node


class NotesTree:
    """يدير شجرة الملاحظات كاملة: الجذر، البحث، الحفظ، التحميل، العرض."""

    def __init__(self):
        self.root = Node("الجذر (Root)", node_type="heading", node_id=0)
        Node._next_id = 1  # الجذر لا يُحسب ضمن الترقيم التلقائي

    # ---------- عمليات أساسية ----------

    def find_node(self, node_id, current=None):
        """البحث عن عقدة بمعرفها (ID) في كامل الشجرة."""
        if current is None:
            current = self.root
        if current.id == node_id:
            return current
        for child in current.children:
            found = self.find_node(node_id, child)
            if found:
                return found
        return None

    def add_heading(self, title, parent_id=0):
        parent = self.find_node(parent_id)
        if parent is None:
            print("⚠️  لم يتم العثور على العنصر الأب المحدد.")
            return None
        new_node = Node(title, node_type="heading")
        parent.add_child(new_node)
        return new_node

    def add_content(self, title, parent_id, content_type="bullet"):
        parent = self.find_node(parent_id)
        if parent is None:
            print("⚠️  لم يتم العثور على العنصر الأب المحدد.")
            return None
        new_node = Node(title, node_type="content", content_type=content_type)
        parent.add_child(new_node)
        return new_node

    def delete_node(self, node_id, current=None):
        """حذف عقدة (وكل ما تحتها) بواسطة معرفها."""
        if current is None:
            current = self.root
        for child in current.children:
            if child.id == node_id:
                current.children.remove(child)
                return True
            if self.delete_node(node_id, child):
                return True
        return False

    # ---------- العرض الشجري ----------

    def print_tree(self, node=None, indent=0):
        if node is None:
            node = self.root
            print("📚 الهيكل الكامل:\n")

        prefix = "    " * indent
        if node.id != 0:  # لا نطبع اسم الجذر نفسه
            if node.node_type == "heading":
                icon = "📁"
                print(f"{prefix}{icon} [{node.id}] {node.title}")
            else:
                icon = "•" if node.content_type == "bullet" else "📝"
                print(f"{prefix}{icon} [{node.id}] {node.title}")

        for child in node.children:
            self.print_tree(child, indent + 1 if node.id != 0 else indent)

    def print_headings_only(self, node=None, indent=0):
        """طباعة العناوين فقط (مفيدة عند اختيار أب لإضافة عنصر جديد)."""
        if node is None:
            node = self.root
            print("\n🗂️  قائمة العناوين المتاحة:")
            print(f"{'    '*indent}📁 [0] {node.title}")

        for child in node.children:
            if child.node_type == "heading":
                prefix = "    " * (indent + 1)
                print(f"{prefix}📁 [{child.id}] {child.title}")
                self.print_headings_only(child, indent + 1)

    # ---------- الحفظ والتحميل ----------

    def save(self, filename=DATA_FILE):
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.root.to_dict(), f, ensure_ascii=False, indent=2)
        print(f"✅ تم الحفظ بنجاح في الملف: {filename}")

    def load(self, filename=DATA_FILE):
        if not os.path.exists(filename):
            print("ℹ️  لا يوجد ملف بيانات سابق، سيتم البدء بشجرة جديدة.")
            return
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.root = Node.from_dict(data)
        print(f"✅ تم تحميل البيانات من الملف: {filename}")


# ================= واجهة سطر الأوامر (CLI) =================

def print_menu():
    print("\n" + "=" * 45)
    print("   برنامج تنظيم الملاحظات الهرمي")
    print("=" * 45)
    print("1) إضافة عنوان رئيسي/فرعي جديد")
    print("2) إضافة فقرة أو نقطة تحت عنوان")
    print("3) عرض الهيكل الكامل")
    print("4) حذف عنصر")
    print("5) حفظ البيانات")
    print("6) الخروج (مع حفظ تلقائي)")
    print("=" * 45)


def ask_parent(tree):
    tree.print_headings_only()
    try:
        parent_id = input("\nأدخل رقم (ID) العنوان الأب [اضغط Enter للجذر الرئيسي]: ").strip()
        return int(parent_id) if parent_id else 0
    except ValueError:
        print("⚠️  إدخال غير صحيح، سيتم استخدام الجذر الرئيسي.")
        return 0


def main():
    tree = NotesTree()
    tree.load()  # تحميل أي بيانات محفوظة سابقاً عند بدء التشغيل

    while True:
        print_menu()
        choice = input("اختر رقم العملية: ").strip()

        if choice == "1":
            title = input("أدخل عنوان العنصر الجديد: ").strip()
            if not title:
                print("⚠️  لا يمكن ترك العنوان فارغاً.")
                continue
            parent_id = ask_parent(tree)
            node = tree.add_heading(title, parent_id)
            if node:
                print(f"✅ تمت إضافة العنوان بنجاح، رقمه: {node.id}")

        elif choice == "2":
            title = input("أدخل نص الفقرة أو النقطة: ").strip()
            if not title:
                print("⚠️  لا يمكن ترك النص فارغاً.")
                continue
            parent_id = ask_parent(tree)
            ctype = input("نوع المحتوى؟ (1=نقطة Bullet / 2=فقرة Paragraph) [افتراضي 1]: ").strip()
            content_type = "paragraph" if ctype == "2" else "bullet"
            node = tree.add_content(title, parent_id, content_type)
            if node:
                print(f"✅ تمت الإضافة بنجاح، رقمها: {node.id}")

        elif choice == "3":
            tree.print_tree()

        elif choice == "4":
            tree.print_tree()
            try:
                node_id = int(input("\nأدخل رقم (ID) العنصر المراد حذفه: ").strip())
                if tree.delete_node(node_id):
                    print("🗑️  تم الحذف بنجاح.")
                else:
                    print("⚠️  لم يتم العثور على العنصر.")
            except ValueError:
                print("⚠️  إدخال غير صحيح.")

        elif choice == "5":
            tree.save()

        elif choice == "6":
            tree.save()
            print("👋 تم الحفظ، إلى اللقاء!")
            sys.exit(0)

        else:
            print("⚠️  خيار غير صحيح، حاول مرة أخرى.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  تم إيقاف البرنامج يدوياً.")
        sys.exit(0)
