#!/usr/bin/env python3
"""Simulated phishing email templates — TRAINING ONLY.

IMPORTANT — legal and ethical rules:
- These templates are for simulated phishing training of the user's OWN
  staff, ONLY with written permission from the company.
- This tool ONLY generates the simulated email content and tracks clicks in
  a local demo. It does NOT send any email. Sending is done (if at all) by
  the trainer, to their own staff, with permission, outside this tool.
- Every simulated email is clearly labelled "TRAINING SIMULATION" in the
  subject and at the top of the body, so nobody is deceived about the nature
  of the exercise.

Templates contain no real links: the demo link points to the local training
platform (http://127.0.0.1:3131/sim/click/<id>) so a click in the demo is
recorded and the employee sees a training page explaining the simulation.
"""
from dataclasses import dataclass

SIM_LABEL_EN = "⚠️ TRAINING SIMULATION — This is a security training exercise, not a real email. Do not enter any real password."
SIM_LABEL_FR = "⚠️ SIMULATION DE FORMATION (TRAINING SIMULATION) — Ceci est un exercice de formation à la sécurité, pas un vrai e-mail. N'entrez aucun vrai mot de passe."


@dataclass
class PhishingTemplate:
    id: str
    name_en: str
    name_fr: str
    subject_en: str
    subject_fr: str
    body_en: str
    body_fr: str
    difficulty: str  # easy / medium / hard

    def subject(self, lang="en"):
        base = self.subject_fr if lang == "fr" else self.subject_en
        return f"[TRAINING SIMULATION] {base}"

    def body(self, lang="en", employee_name="Employee", company="Demo Company",
             sim_id=0):
        raw = self.body_fr if lang == "fr" else self.body_en
        label = SIM_LABEL_FR if lang == "fr" else SIM_LABEL_EN
        link = f"http://127.0.0.1:3131/sim/click/{sim_id}"
        text = raw.format(employee=employee_name, company=company, link=link)
        return f"{label}\n\n{text}\n\n---\n{label}"


TEMPLATES = [
    PhishingTemplate(
        id="fake-invoice",
        name_en="Fake invoice (attachment trap)",
        name_fr="Fausse facture (pièce jointe piégée)",
        subject_en="Invoice #2026-1147 — payment overdue",
        subject_fr="Facture n° 2026-1147 — paiement en retard",
        difficulty="easy",
        body_en=(
            "Hello {employee},\n\nYour invoice from {company} is overdue. "
            "Please open the attached document and confirm the payment today "
            "to avoid a late fee.\n\nClick here to view the invoice: {link}\n\n"
            "Finance Department, {company}"),
        body_fr=(
            "Bonjour {employee},\n\nVotre facture de {company} est en retard. "
            "Veuillez ouvrir le document joint et confirmer le paiement "
            "aujourd'hui pour éviter des frais de retard.\n\nCliquez ici pour "
            "voir la facture : {link}\n\nService financier, {company}"),
    ),
    PhishingTemplate(
        id="password-reset",
        name_en="Fake password reset (urgency)",
        name_fr="Fausse réinitialisation de mot de passe (urgence)",
        subject_en="URGENT: Your work account will be locked in 24h",
        subject_fr="URGENT : Votre compte professionnel sera bloqué dans 24 h",
        difficulty="medium",
        body_en=(
            "Hello {employee},\n\nWe detected unusual activity on your work "
            "account. For your security, you must reset your password within "
            "24 hours, or your account will be locked.\n\nReset your password "
            "here: {link}\n\nIT Security Team, {company}"),
        body_fr=(
            "Bonjour {employee},\n\nNous avons détecté une activité inhabituelle "
            "sur votre compte professionnel. Pour votre sécurité, vous devez "
            "réinitialiser votre mot de passe dans les 24 heures, sinon votre "
            "compte sera bloqué.\n\nRéinitialisez votre mot de passe ici : "
            "{link}\n\nÉquipe sécurité informatique, {company}"),
    ),
    PhishingTemplate(
        id="delivery-notice",
        name_en="Fake delivery notice (curiosity)",
        name_fr="Faux avis de livraison (curiosité)",
        subject_en="Your parcel could not be delivered",
        subject_fr="Votre colis n'a pas pu être livré",
        difficulty="medium",
        body_en=(
            "Hello {employee},\n\nYour parcel is waiting at our depot. The "
            "delivery failed because the address was incomplete.\n\nConfirm "
            "your address to reschedule delivery: {link}\n\nDelivery Service, "
            "{company}"),
        body_fr=(
            "Bonjour {employee},\n\nVotre colis vous attend à notre dépôt. La "
            "livraison a échoué car l'adresse était incomplète.\n\nConfirmez "
            "votre adresse pour reprogrammer la livraison : {link}\n\n"
            "Service de livraison, {company}"),
    ),
    PhishingTemplate(
        id="boss-request",
        name_en="Fake boss request (authority)",
        name_fr="Fausse demande du patron (autorité)",
        subject_en="Quick request — gift cards for clients",
        subject_fr="Petite demande — cartes cadeaux pour les clients",
        difficulty="hard",
        body_en=(
            "Hello {employee},\n\nI am in a meeting and I need your help. "
            "Please buy 4 gift cards of 500 DH each for our clients and send "
            "me the codes by email. It is urgent, I will explain later.\n\n"
            "You can find them here: {link}\n\nThank you,\nThe Director, "
            "{company}"),
        body_fr=(
            "Bonjour {employee},\n\nJe suis en réunion et j'ai besoin de votre "
            "aide. Merci d'acheter 4 cartes cadeaux de 500 DH chacune pour nos "
            "clients et de m'envoyer les codes par e-mail. C'est urgent, je "
            "vous expliquerai plus tard.\n\nVous pouvez les trouver ici : "
            "{link}\n\nMerci,\nLe Directeur, {company}"),
    ),
]


def list_templates():
    return list(TEMPLATES)


def get_template(template_id):
    for t in TEMPLATES:
        if t.id == template_id:
            return t
    raise ValueError(f"Unknown phishing template: {template_id}")
