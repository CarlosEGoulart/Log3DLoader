import unittest

from log3dloader.domain.container import Container, ContainerTemplate
from log3dloader.domain.errors import DomainValidationError


class ContainerTests(unittest.TestCase):
    def make_template(self, **overrides):
        values = {
            "id": "CT-1",
            "length_mm": 12000,
            "width_mm": 2400,
            "height_mm": 2600,
            "max_payload_g": 20_000_000,
        }
        values.update(overrides)
        return ContainerTemplate(**values)

    def test_template_is_valid_and_immutable(self):
        template = self.make_template()
        self.assertEqual(74_880_000_000, template.volume_mm3)
        with self.assertRaises((AttributeError, TypeError)):
            template.length_mm = 1

    def test_template_rejects_invalid_identifier(self):
        for identifier in ("", " ", None, 7):
            with self.subTest(identifier=identifier):
                with self.assertRaises(DomainValidationError):
                    self.make_template(id=identifier)

    def test_template_rejects_invalid_dimensions(self):
        for field in ("length_mm", "width_mm", "height_mm"):
            for value in (0, -1, 1000.5, "1000", True):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(DomainValidationError):
                        self.make_template(**{field: value})

    def test_template_rejects_invalid_payload(self):
        for value in (-1, 1.5, "1000", True):
            with self.subTest(value=value):
                with self.assertRaises(DomainValidationError):
                    self.make_template(max_payload_g=value)

    def test_container_index_starts_at_one(self):
        template = self.make_template()
        self.assertEqual(1, Container(index=1, template=template).index)
        for index in (0, -1, 1.5, "1", True):
            with self.subTest(index=index):
                with self.assertRaises(DomainValidationError):
                    Container(index=index, template=template)

    def test_container_requires_template(self):
        with self.assertRaises(DomainValidationError):
            Container(index=1, template=object())

    def test_container_is_immutable(self):
        container = Container(index=1, template=self.make_template())
        with self.assertRaises((AttributeError, TypeError)):
            container.index = 2


if __name__ == "__main__":
    unittest.main()
