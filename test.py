import google.generativeai as genai

genai.configure(api_key="AIzaSyDPWNQ56p8MuxvpeI-NxOadB2TfRF-gJA4")

for model in genai.list_models():
    print(model.name)