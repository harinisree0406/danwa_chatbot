import 'package:flutter/material.dart';

import 'main.dart';

class DishTile extends StatelessWidget {
  const DishTile(this.name, this.detail, this.veg, this.onAdd, {super.key});
  final String name, detail;
  final bool veg;
  final VoidCallback onAdd;

  @override
  Widget build(BuildContext context) => ListTile(
    contentPadding: const EdgeInsets.symmetric(horizontal: 12),
    leading: Icon(
      Icons.radio_button_checked,
      size: 18,
      color: veg ? Colors.green : Colors.red.shade700,
    ),
    title: Text(name, style: const TextStyle(fontWeight: FontWeight.w600)),
    subtitle: Text(detail),
    trailing: OutlinedButton(onPressed: onAdd, child: const Text('Add')),
  );
}

class ShopCard extends StatelessWidget {
  const ShopCard(this.shop, this.onCommand, {super.key});
  final Map<String, dynamic> shop;
  final void Function(String) onCommand;

  @override
  Widget build(BuildContext context) => Card(
    color: Colors.white,
    clipBehavior: Clip.antiAlias,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Container(
          color: green,
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                shop['name'],
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                ),
              ),
              Text(
                '${shop['category']} in ${shop['area']}, ${shop['distance']} km away\n'
                '★ ${shop['rating']}, open ${shop['hours']}',
                style: const TextStyle(color: Colors.white, height: 1.6),
              ),
            ],
          ),
        ),
        for (final d in shop['menu'])
          DishTile(
            d['name'],
            '₹${d['price']}',
            d['veg'],
            () => onCommand('add 1 ${d['name']} from ${shop['name']}'),
          ),
      ],
    ),
  );
}
