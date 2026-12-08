from setuptools import find_packages, setup

package_name = "edrom_vision"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", ["launch/sim.launch.py", "launch/vision.launch.py"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Francisco Ferreira Pereira",
    maintainer_email="franchico.f.pereira@gmail.com",
    description="Visao para o desafio EDROM",
    license="MIT",
    entry_points={
        "console_scripts": [
            "vision_node = edrom_vision.vision_node:main",
        ],
    },
)
