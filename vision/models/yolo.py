from ultralytics import YOLO


def build_yolo(pretrained=True):

    if pretrained:
        model = YOLO("yolo26n-cls.pt")
    else:
        model = YOLO("yolo26n-cls.yaml")

    return model