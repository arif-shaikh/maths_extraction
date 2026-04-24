from texify.inference import load_model, predict

model = load_model()
print(predict(model, "page_0.png"))