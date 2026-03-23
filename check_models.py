import google.generativeai as genai
import streamlit as st

api_key = "AIzaSyBc8Pt5DoF4Pd8RS6t4WKZq4q76ZeTrBYE"
genai.configure(api_key=api_key)

print("Available models:")
for m in genai.list_models():
    if 'generateContent' in m.supported_generation_methods:
        print(f"- {m.name}")
