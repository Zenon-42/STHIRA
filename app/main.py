from viewer import show_model


# MODEL_PATH = "models/sample_box_barge.stl"
MODEL_PATH = "models/cruise_ship.stl"


def main():
    show_model(MODEL_PATH)

    input("Press Enter to exit...")


if __name__ == "__main__":
    main()