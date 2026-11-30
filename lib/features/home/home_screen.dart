import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../../core/theme/app_theme.dart';
import '../detection/detection_screen.dart';
import '../info/info_screens.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({
    super.key,
    required this.onNavigate,
    required this.onShowTutorial,
    required this.bannerKey,
    required this.gradeCategoryKey,
    required this.tipsKey,
    required this.historyBtnKey,
  });

  final ValueChanged<int> onNavigate;
  final VoidCallback onShowTutorial;

  final GlobalKey bannerKey;
  final GlobalKey gradeCategoryKey;
  final GlobalKey tipsKey;
  final GlobalKey historyBtnKey;

  void _open(BuildContext context, Widget page) {
    Navigator.of(context).push(MaterialPageRoute(builder: (_) => page));
  }

  void _showScanOptions(BuildContext context) {
    final ImagePicker picker = ImagePicker();
    showModalBottomSheet(
      context: context,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (BuildContext context) {
        return Container(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text(
                'Pilih Metode Grading Pisang',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 20),
              ListTile(
                leading: const CircleAvatar(
                  backgroundColor: AppColors.mint,
                  child: Icon(Icons.camera_alt, color: AppColors.charcoal),
                ),
                title: const Text(
                  'Ambil Foto',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
                subtitle: const Text('Gunakan kamera secara langsung'),
                onTap: () async {
                  Navigator.pop(context);
                  final XFile? image = await picker.pickImage(
                    source: ImageSource.camera,
                  );
                  if (image != null && context.mounted) {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) =>
                            DetectionScreen(initialImage: image),
                      ),
                    );
                  }
                },
              ),
              const Divider(),
              ListTile(
                leading: const CircleAvatar(
                  backgroundColor: AppColors.mint,
                  child: Icon(Icons.photo_library, color: AppColors.charcoal),
                ),
                title: const Text(
                  'Pilih dari Galeri',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
                subtitle: const Text('Ambil foto dari penyimpanan perangkat'),
                onTap: () async {
                  Navigator.pop(context);
                  final XFile? image = await picker.pickImage(
                    source: ImageSource.gallery,
                  );
                  if (image != null && context.mounted) {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) =>
                            DetectionScreen(initialImage: image),
                      ),
                    );
                  }
                },
              ),
              const SizedBox(height: 10),
            ],
          ),
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: CustomScrollView(
          slivers: [
            SliverToBoxAdapter(
              child: Container(
                padding: const EdgeInsets.fromLTRB(22, 18, 22, 28),
                decoration: const BoxDecoration(
                  gradient: LinearGradient(
                    colors: [AppColors.green, AppColors.yellow],
                  ),
                  borderRadius: BorderRadius.vertical(
                    bottom: Radius.circular(28),
                  ),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Expanded(
                          child: Text(
                            'Halo, Sahabat Pisang! 👋',
                            style: TextStyle(
                              color: Colors.white,
                              fontSize: 20,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                        ),
                        IconButton(
                          tooltip: 'Tampilkan Tutorial Fitur',
                          onPressed: onShowTutorial,
                          icon: const Icon(
                            Icons.help_outline_rounded,
                            color: AppColors.green,
                          ),
                        ),
                        IconButton(
                          tooltip: 'Panduan Foto',
                          onPressed: () => _open(context, const GuideScreen()),
                          icon: const Icon(
                            Icons.notifications_none,
                            color: Colors.white,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 3),
                    const Text(
                      'Ayo mulai deteksi kualitas pisangmu.',
                      style: TextStyle(color: AppColors.charcoal),
                    ),
                    const SizedBox(height: 22),

                    // FITUR 1: Banner AI
                    InkWell(
                      key: bannerKey,
                      onTap: () => _showScanOptions(context),
                      borderRadius: BorderRadius.circular(22),
                      child: Container(
                        padding: const EdgeInsets.all(18),
                        decoration: BoxDecoration(
                          color: const Color(0xFFFFF4C2),
                          borderRadius: BorderRadius.circular(22),
                        ),
                        child: const Row(
                          children: [
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    'Grading Pisang\nLebih Mudah\nDengan AI',
                                    style: TextStyle(
                                      fontSize: 19,
                                      height: 1.25,
                                      fontWeight: FontWeight.w900,
                                      color: AppColors.charcoal,
                                    ),
                                  ),
                                  SizedBox(height: 12),
                                  Text(
                                    'Ketuk untuk mulai periksa kualitas buah ➔',
                                    style: TextStyle(
                                      fontSize: 12,
                                      fontWeight: FontWeight.w600,
                                      color: AppColors.charcoal,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            Text('🍌', style: TextStyle(fontSize: 62)),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(20, 22, 20, 28),
              sliver: SliverList(
                delegate: SliverChildListDelegate([
                  // FITUR 2: Kategori Grade A, B, C, D (Grid 2x2)
                  Container(
                    key: gradeCategoryKey,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Kategori Grade',
                          style: TextStyle(
                            fontSize: 17,
                            fontWeight: FontWeight.w800,
                            color: AppColors.text,
                          ),
                        ),
                        const SizedBox(height: 12),
                        const Row(
                          children: [
                            Expanded(
                              child: _GradeCard(
                                grade: 'A',
                                label: 'Kualitas baik',
                                color: AppColors.green,
                                emoji: '🍌',
                              ),
                            ),
                            SizedBox(width: 12),
                            Expanded(
                              child: _GradeCard(
                                grade: 'B',
                                label: 'Cukup baik',
                                color: AppColors.yellow,
                                emoji: '🍌',
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        const Row(
                          children: [
                            Expanded(
                              child: _GradeCard(
                                grade: 'C',
                                label: 'Kurang layak',
                                color: Color(0xFFC94343),
                                emoji: '🍌',
                              ),
                            ),
                            SizedBox(width: 12),
                            Expanded(
                              child: _GradeCard(
                                grade: 'D',
                                label: 'Tidak layak',
                                color: Color(0xFF7A2E2E),
                                emoji: '🍌',
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 26),

                  // FITUR 3: Tips Foto yang Baik
                  Container(
                    key: tipsKey,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Tips foto yang baik',
                          style: TextStyle(
                            fontSize: 17,
                            fontWeight: FontWeight.w800,
                            color: AppColors.text,
                          ),
                        ),
                        const SizedBox(height: 10),
                        Card(
                          child: ListTile(
                            leading: const CircleAvatar(
                              backgroundColor: AppColors.mint,
                              child: Icon(
                                Icons.lightbulb_outline,
                                color: AppColors.green,
                              ),
                            ),
                            title: const Text(
                              'Gunakan cahaya yang cukup',
                              style: TextStyle(fontWeight: FontWeight.w700),
                            ),
                            subtitle: const Text(
                              'Foto satu objek pisang dengan latar yang sederhana.',
                            ),
                            trailing: const Icon(Icons.chevron_right),
                            onTap: () => _open(context, const GuideScreen()),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),

                  // FITUR 4: Tombol Lihat Riwayat Deteksi
                  OutlinedButton.icon(
                    key: historyBtnKey,
                    onPressed: () => onNavigate(1),
                    icon: const Icon(Icons.history),
                    label: const Text('Lihat Riwayat Deteksi'),
                  ),
                ]),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _GradeCard extends StatelessWidget {
  const _GradeCard({
    required this.grade,
    required this.label,
    required this.color,
    required this.emoji,
  });

  final String grade;
  final String label;
  final Color color;
  final String emoji;

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 5),
          child: Column(
            children: [
              Text(emoji, style: const TextStyle(fontSize: 27)),
              const SizedBox(height: 7),
              Text(
                'Grade $grade',
                style: TextStyle(color: color, fontWeight: FontWeight.w900),
              ),
              const SizedBox(height: 4),
              Text(
                label,
                textAlign: TextAlign.center,
                style: const TextStyle(color: AppColors.muted, fontSize: 10),
              ),
            ],
          ),
        ),
      );
}
