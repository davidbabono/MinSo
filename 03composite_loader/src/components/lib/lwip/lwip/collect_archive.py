import os
import subprocess

def collect_pic_objects(root_dir, output_archive):
    # 1. Collect all *.pic.o files
    pic_files = []
    for root, dirs, files in os.walk(root_dir):
        for file in files:
            if file.endswith(".pic.o"):
                pic_files.append(os.path.join(root, file))

    if not pic_files:
        print("No .pic.o files found!")
        return

    # 2. Remove existing archive if it exists
    if os.path.exists(output_archive):
        os.remove(output_archive)

    # 3. Use ar to create archive
    cmd = ["ar", "rcs", output_archive] + pic_files
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"Archive created: {output_archive} with {len(pic_files)} objects.")

if __name__ == "__main__":
    collect_pic_objects(root_dir=".", output_archive="liblwip_pic.a")

