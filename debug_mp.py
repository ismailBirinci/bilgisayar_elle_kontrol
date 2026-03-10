
import mediapipe as mp
import os

print(f"Mediapipe location: {os.path.dirname(mp.__file__)}")
mp_path = os.path.dirname(mp.__file__)
print("Contents of mediapipe package:")
try:
    for item in os.listdir(mp_path):
        print(f" - {item}")
        if item == 'framework':
            print("   Framework contents:")
            for sub in os.listdir(os.path.join(mp_path, item)):
                print(f"     - {sub}")
except Exception as e:
    print(f"Error listing: {e}")

try:
    import mediapipe.framework
    print("Successfully imported mediapipe.framework")
except ImportError as e:
    print(f"Failed to import mediapipe.framework: {e}")

try:
    from mediapipe.framework.formats import landmark_pb2
    print("Successfully imported landmark_pb2")
except ImportError as e:
    print(f"Failed to import landmark_pb2: {e}")
