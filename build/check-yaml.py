import yaml
import sys

yaml_file = sys.argv[1]

try:
    with open(f"./build/{yaml_file}", "r") as stream:
        body = yaml.safe_load(stream)
    sys.exit(0)
except yaml.YAMLError as e:
    print(e)
    sys.exit(-1)
except FileNotFoundError as e:
    print(f"File not found: {yaml_file}")
    sys.exit(-1)
